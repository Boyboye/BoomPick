"""SQLite persistent repository.

Zero-credential local persistence for BoomPick MVP:
- Enforces unique fixtures by (provider, provider_id) and id.
- Enforces append-only pre-kickoff predictions (INSERT OR IGNORE).
- Updates only settlement fields on predictions, preserving original odds/probabilities.
- Stores money amounts in whole kobo integers.
"""

import sqlite3
from datetime import UTC, date, datetime
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import uuid4

from ..domain.enums import FixtureStatus, ResultStatus
from ..domain.models import (
    AccumulatorPlan,
    AccumulatorRecord,
    AutomationRunRecord,
    Competition,
    Fixture,
    MarketOdd,
    MatchAnalysis,
    PredictionRecord,
    SelectionCandidate,
    Team,
)
from .base import Repository


class SQLiteRepository(Repository):
    name = "sqlite"

    def __init__(self, db_path: str = "data/boompick.db") -> None:
        self._db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA foreign_keys=ON;")
            self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS competitions (
                id TEXT PRIMARY KEY,
                provider TEXT NOT NULL DEFAULT 'default',
                provider_id TEXT NOT NULL,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                season TEXT NOT NULL,
                UNIQUE(provider, provider_id)
            );

            CREATE TABLE IF NOT EXISTS teams (
                id TEXT PRIMARY KEY,
                provider TEXT NOT NULL DEFAULT 'default',
                provider_id TEXT NOT NULL,
                name TEXT NOT NULL,
                competition_id TEXT NOT NULL,
                UNIQUE(provider, provider_id)
            );

            CREATE TABLE IF NOT EXISTS fixtures (
                id TEXT PRIMARY KEY,
                provider TEXT NOT NULL DEFAULT 'default',
                provider_id TEXT NOT NULL,
                home_team_id TEXT NOT NULL,
                away_team_id TEXT NOT NULL,
                competition_id TEXT NOT NULL,
                kickoff_time TEXT NOT NULL,
                kickoff_date TEXT NOT NULL,
                status TEXT NOT NULL,
                home_score INTEGER,
                away_score INTEGER,
                UNIQUE(provider, provider_id)
            );
            CREATE INDEX IF NOT EXISTS idx_fixtures_date ON fixtures(kickoff_date);

            CREATE TABLE IF NOT EXISTS match_analyses (
                fixture_id TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS market_odds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fixture_id TEXT NOT NULL,
                bookmaker TEXT NOT NULL,
                market TEXT NOT NULL,
                selection TEXT NOT NULL,
                decimal_odds REAL NOT NULL,
                captured_at TEXT NOT NULL,
                UNIQUE(fixture_id, bookmaker, market, selection)
            );
            CREATE INDEX IF NOT EXISTS idx_market_odds_fixture ON market_odds(fixture_id);

            CREATE TABLE IF NOT EXISTS selections (
                id TEXT PRIMARY KEY,
                fixture_id TEXT NOT NULL,
                kickoff_date TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_selections_date ON selections(kickoff_date);

            CREATE TABLE IF NOT EXISTS predictions (
                id TEXT PRIMARY KEY,
                prediction_date TEXT NOT NULL,
                fixture_id TEXT NOT NULL,
                market TEXT NOT NULL,
                selection TEXT NOT NULL,
                result_status TEXT NOT NULL,
                model_version TEXT NOT NULL,
                predicted_at TEXT NOT NULL,
                stake_kobo INTEGER NOT NULL,
                profit_loss_kobo INTEGER,
                is_sandbox INTEGER NOT NULL DEFAULT 0,
                payload_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_predictions_date ON predictions(prediction_date);
            CREATE INDEX IF NOT EXISTS idx_predictions_status ON predictions(result_status);

            CREATE TABLE IF NOT EXISTS accumulators (
                id TEXT PRIMARY KEY,
                prediction_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS automation_runs (
                id TEXT PRIMARY KEY,
                job_type TEXT NOT NULL,
                target_date TEXT NOT NULL,
                started_at TEXT NOT NULL,
                status TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_automation_started ON automation_runs(started_at DESC);
            """
        )
        self._conn.commit()

    def ensure_reference_data(self, competitions: list[Competition], teams: list[Team]) -> None:
        with self._lock:
            for c in competitions:
                self._conn.execute(
                    """
                    INSERT OR IGNORE INTO competitions (id, provider, provider_id, name, country, season)
                    VALUES (?, 'default', ?, ?, ?, ?)
                    """,
                    (c.id, c.provider_id, c.name, c.country, c.season),
                )
            for t in teams:
                self._conn.execute(
                    """
                    INSERT OR IGNORE INTO teams (id, provider, provider_id, name, competition_id)
                    VALUES (?, 'default', ?, ?, ?)
                    """,
                    (t.id, t.provider_id, t.name, t.competition_id),
                )
            self._conn.commit()

    def get_competition(self, competition_id: str) -> Competition | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT id, provider_id, name, country, season FROM competitions WHERE id = ?",
                (competition_id,),
            ).fetchone()
        if row is None:
            return None
        return Competition(**dict(row))

    def get_team(self, team_id: str) -> Team | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT id, provider_id, name, competition_id FROM teams WHERE id = ?",
                (team_id,),
            ).fetchone()
        if row is None:
            return None
        return Team(**dict(row))

    def upsert_fixtures(self, fixtures: list[Fixture]) -> None:
        with self._lock:
            for f in fixtures:
                self._conn.execute(
                    """
                    INSERT INTO fixtures (
                        id, provider, provider_id, home_team_id, away_team_id,
                        competition_id, kickoff_time, kickoff_date, status, home_score, away_score
                    ) VALUES (?, 'default', ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        kickoff_time = excluded.kickoff_time,
                        kickoff_date = excluded.kickoff_date,
                        status = excluded.status,
                        home_score = COALESCE(excluded.home_score, fixtures.home_score),
                        away_score = COALESCE(excluded.away_score, fixtures.away_score)
                    """,
                    (
                        f.id,
                        f.provider_id,
                        f.home_team_id,
                        f.away_team_id,
                        f.competition_id,
                        f.kickoff_time.isoformat(),
                        f.kickoff_time.date().isoformat(),
                        f.status.value,
                        f.home_score,
                        f.away_score,
                    ),
                )
            self._conn.commit()

    @staticmethod
    def _row_to_fixture(row: sqlite3.Row) -> Fixture:
        return Fixture(
            id=row["id"],
            provider_id=row["provider_id"],
            home_team_id=row["home_team_id"],
            away_team_id=row["away_team_id"],
            competition_id=row["competition_id"],
            kickoff_time=datetime.fromisoformat(row["kickoff_time"]),
            status=FixtureStatus(row["status"]),
            home_score=row["home_score"],
            away_score=row["away_score"],
        )

    def list_fixtures(self, on_date: date | None = None) -> list[Fixture]:
        with self._lock:
            if on_date is not None:
                rows = self._conn.execute(
                    "SELECT * FROM fixtures WHERE kickoff_date = ? ORDER BY kickoff_time ASC",
                    (on_date.isoformat(),),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM fixtures ORDER BY kickoff_time ASC"
                ).fetchall()
        return [self._row_to_fixture(r) for r in rows]

    def get_fixture(self, fixture_id: str) -> Fixture | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM fixtures WHERE id = ?", (fixture_id,)
            ).fetchone()
        return self._row_to_fixture(row) if row else None

    def update_fixture_result(
        self,
        fixture_id: str,
        status: FixtureStatus,
        home_score: int | None,
        away_score: int | None,
    ) -> Fixture | None:
        with self._lock:
            self._conn.execute(
                """
                UPDATE fixtures
                SET status = ?, home_score = ?, away_score = ?
                WHERE id = ?
                """,
                (status.value, home_score, away_score, fixture_id),
            )
            self._conn.commit()
        return self.get_fixture(fixture_id)

    def set_analysis(self, analysis: MatchAnalysis) -> None:
        now = datetime.now(UTC).replace(tzinfo=None).isoformat()
        payload = analysis.model_dump_json()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO match_analyses (fixture_id, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(fixture_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (analysis.fixture_id, payload, now),
            )
            self._conn.commit()

    def get_analysis(self, fixture_id: str) -> MatchAnalysis | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload_json FROM match_analyses WHERE fixture_id = ?",
                (fixture_id,),
            ).fetchone()
        return MatchAnalysis.model_validate_json(row["payload_json"]) if row else None

    def list_analyses(self) -> list[MatchAnalysis]:
        with self._lock:
            rows = self._conn.execute("SELECT payload_json FROM match_analyses").fetchall()
        return [MatchAnalysis.model_validate_json(r["payload_json"]) for r in rows]

    def save_odds(self, odds: list[MarketOdd]) -> None:
        with self._lock:
            for odd in odds:
                self._conn.execute(
                    """
                    INSERT INTO market_odds (
                        fixture_id, bookmaker, market, selection, decimal_odds, captured_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(fixture_id, bookmaker, market, selection) DO UPDATE SET
                        decimal_odds = excluded.decimal_odds,
                        captured_at = excluded.captured_at
                    """,
                    (
                        odd.fixture_id,
                        odd.bookmaker,
                        odd.market.value,
                        odd.selection.value,
                        odd.decimal_odds,
                        odd.captured_at.isoformat(),
                    ),
                )
            self._conn.commit()

    def list_odds(self, fixture_id: str) -> list[MarketOdd]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT fixture_id, bookmaker, market, selection, decimal_odds, captured_at
                FROM market_odds WHERE fixture_id = ?
                """,
                (fixture_id,),
            ).fetchall()
        return [
            MarketOdd(
                fixture_id=r["fixture_id"],
                bookmaker=r["bookmaker"],
                market=r["market"],
                selection=r["selection"],
                decimal_odds=r["decimal_odds"],
                captured_at=datetime.fromisoformat(r["captured_at"]),
            )
            for r in rows
        ]

    def set_selections(self, selections: list[SelectionCandidate]) -> None:
        with self._lock:
            for s in selections:
                self._conn.execute(
                    """
                    INSERT INTO selections (id, fixture_id, kickoff_date, payload_json)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        payload_json = excluded.payload_json
                    """,
                    (s.id, s.fixture_id, s.kickoff_time.date().isoformat(), s.model_dump_json()),
                )
            self._conn.commit()

    def list_selections(self, on_date: date | None = None) -> list[SelectionCandidate]:
        with self._lock:
            if on_date is not None:
                rows = self._conn.execute(
                    "SELECT payload_json FROM selections WHERE kickoff_date = ?",
                    (on_date.isoformat(),),
                ).fetchall()
            else:
                rows = self._conn.execute("SELECT payload_json FROM selections").fetchall()
        return [SelectionCandidate.model_validate_json(r["payload_json"]) for r in rows]

    def save_accumulator(self, plan: AccumulatorPlan, stake: float) -> AccumulatorRecord:
        record = AccumulatorRecord(
            id=str(uuid4()),
            prediction_date=plan.date,
            target_odds=plan.target_odds,
            combined_odds=plan.combined_odds,
            estimated_probability=plan.estimated_probability,
            status=ResultStatus.PENDING,
            total_stake=stake,
            potential_return=round(stake * plan.combined_odds, 2),
            prediction_ids=[s.prediction_id for s in plan.selections if s.prediction_id],
            created_at=datetime.now(UTC).replace(tzinfo=None),
        )
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO accumulators (id, prediction_date, created_at, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.prediction_date.isoformat(),
                    record.created_at.isoformat(),
                    record.model_dump_json(),
                ),
            )
            self._conn.commit()
        return record

    def list_accumulators(self) -> list[AccumulatorRecord]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json FROM accumulators ORDER BY created_at DESC"
            ).fetchall()
        return [AccumulatorRecord.model_validate_json(r["payload_json"]) for r in rows]

    def save_predictions(self, predictions: list[PredictionRecord]) -> int:
        added = 0
        with self._lock:
            for p in predictions:
                cur = self._conn.execute(
                    """
                    INSERT OR IGNORE INTO predictions (
                        id, prediction_date, fixture_id, market, selection,
                        result_status, model_version, predicted_at,
                        stake_kobo, profit_loss_kobo, is_sandbox, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        p.id,
                        p.prediction_date.isoformat(),
                        p.fixture_id,
                        p.market.value,
                        p.selection.value,
                        p.result_status.value,
                        p.model_version,
                        p.predicted_at.isoformat(),
                        p.stake_kobo,
                        p.profit_loss_kobo,
                        int(p.is_sandbox),
                        p.model_dump_json(),
                    ),
                )
                added += cur.rowcount
            self._conn.commit()
        return added

    def list_predictions(self, filters: dict[str, Any] | None = None) -> list[PredictionRecord]:
        filters = filters or {}
        clauses: list[str] = []
        params: list[Any] = []
        if value := filters.get("date"):
            clauses.append("prediction_date = ?")
            params.append(value.isoformat() if isinstance(value, date) else str(value))
        if value := filters.get("result"):
            clauses.append("result_status = ?")
            params.append(value.value if isinstance(value, ResultStatus) else str(value))
        if value := filters.get("market"):
            clauses.append("market = ?")
            params.append(value.value if hasattr(value, "value") else str(value))
        if value := filters.get("model_version"):
            clauses.append("model_version = ?")
            params.append(str(value))

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(
                f"SELECT payload_json FROM predictions {where} ORDER BY predicted_at DESC",
                params,
            ).fetchall()
        return [PredictionRecord.model_validate_json(r["payload_json"]) for r in rows]

    def get_prediction(self, prediction_id: str) -> PredictionRecord | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload_json FROM predictions WHERE id = ?",
                (prediction_id,),
            ).fetchone()
        return PredictionRecord.model_validate_json(row["payload_json"]) if row else None

    def settle_prediction(
        self,
        prediction_id: str,
        status: ResultStatus,
        actual_outcome: bool | None,
        profit_loss_kobo: int,
        settled_at: datetime,
        final_home_score: int | None = None,
        final_away_score: int | None = None,
    ) -> PredictionRecord | None:
        with self._lock:
            existing = self.get_prediction(prediction_id)
            if existing is None:
                return None
            # Only settlement fields are mutable; snapshot odds/probability/model_version stay untouched.
            updated = existing.model_copy(
                update={
                    "result_status": status,
                    "actual_outcome": actual_outcome,
                    "profit_loss_kobo": profit_loss_kobo,
                    "settled_at": settled_at,
                    "final_home_score": final_home_score,
                    "final_away_score": final_away_score,
                }
            )
            self._conn.execute(
                """
                UPDATE predictions
                SET result_status = ?, profit_loss_kobo = ?, payload_json = ?
                WHERE id = ?
                """,
                (status.value, profit_loss_kobo, updated.model_dump_json(), prediction_id),
            )
            self._conn.commit()
            return updated

    def update_prediction_result(
        self, prediction_id: str, status: ResultStatus, actual_outcome: bool | None
    ) -> PredictionRecord | None:
        existing = self.get_prediction(prediction_id)
        if existing is None:
            return None
        if status == ResultStatus.WON:
            pnl = round(existing.stake_kobo * (existing.odds - 1.0))
        elif status == ResultStatus.LOST:
            pnl = -existing.stake_kobo
        else:
            pnl = 0
        return self.settle_prediction(
            prediction_id=prediction_id,
            status=status,
            actual_outcome=actual_outcome,
            profit_loss_kobo=pnl,
            settled_at=datetime.now(UTC).replace(tzinfo=None),
        )

    def clear_sandbox_predictions(self) -> int:
        with self._lock:
            cur = self._conn.execute("DELETE FROM predictions WHERE is_sandbox = 1")
            self._conn.commit()
            return cur.rowcount

    def save_automation_run(self, run: AutomationRunRecord) -> AutomationRunRecord:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO automation_runs (id, job_type, target_date, started_at, status, payload_json)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    payload_json = excluded.payload_json
                """,
                (
                    run.id,
                    run.job_type,
                    run.target_date.isoformat(),
                    run.started_at.isoformat(),
                    run.status,
                    run.model_dump_json(),
                ),
            )
            self._conn.commit()
        return run

    def list_automation_runs(self, limit: int = 30) -> list[AutomationRunRecord]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json FROM automation_runs ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [AutomationRunRecord.model_validate_json(r["payload_json"]) for r in rows]
