"""Supabase Postgres repository via PostgREST (service role).

This keeps secrets server-side and matches the existing Repository interface.
It is intentionally pragmatic for MVP: it uses the service key (server-only)
and stores JSON where flexible, while mapping core fields to columns.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from uuid import uuid4

import httpx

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


def _dt(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    # Supabase returns ISO strings
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _d(value: str | date | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    return date.fromisoformat(str(value)[:10])


class SupabaseRepository(Repository):
    name = "supabase"

    def __init__(self, url: str, service_key: str, timeout: float = 15.0) -> None:
        self.base = url.rstrip("/") + "/rest/v1"
        self.timeout = timeout
        self.headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.request(method, f"{self.base}{path}", headers=self.headers, **kwargs)
        if resp.status_code >= 400:
            raise RuntimeError(f"Supabase repo error {resp.status_code}: {resp.text[:300]}")
        if not resp.text:
            return None
        return resp.json()

    def _get(self, path: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        return self._request("GET", path, params=params) or []

    def _post(self, path: str, json: Any, params: dict[str, Any] | None = None, prefer: str | None = None) -> Any:
        headers = dict(self.headers)
        if prefer:
            headers["Prefer"] = prefer
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base}{path}", headers=headers, params=params, json=json)
        if resp.status_code >= 400:
            # For idempotent inserts we sometimes ignore duplicates.
            raise RuntimeError(f"Supabase repo error {resp.status_code}: {resp.text[:300]}")
        return resp.json() if resp.text else None

    def _patch(self, path: str, json: Any, params: dict[str, Any] | None = None) -> Any:
        return self._request("PATCH", path, params=params, json=json)

    def _delete(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._request("DELETE", path, params=params)

    # --- Reference data ---
    def ensure_reference_data(self, competitions: list[Competition], teams: list[Team]) -> None:
        if competitions:
            rows = [
                {
                    "id": c.id,
                    "provider": "football",
                    "provider_id": c.provider_id,
                    "name": c.name,
                    "country": c.country,
                    "season": c.season,
                }
                for c in competitions
            ]
            # upsert on id
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    f"{self.base}/competitions?on_conflict=id",
                    headers={**self.headers, "Prefer": "resolution=merge-duplicates,return=minimal"},
                    json=rows,
                )
            if resp.status_code >= 400:
                raise RuntimeError(resp.text[:300])
        if teams:
            rows = [
                {
                    "id": t.id,
                    "provider": "football",
                    "provider_id": t.provider_id,
                    "competition_id": t.competition_id,
                    "name": t.name,
                }
                for t in teams
            ]
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    f"{self.base}/teams?on_conflict=id",
                    headers={**self.headers, "Prefer": "resolution=merge-duplicates,return=minimal"},
                    json=rows,
                )
            if resp.status_code >= 400:
                raise RuntimeError(resp.text[:300])

    def get_competition(self, competition_id: str) -> Competition | None:
        rows = self._get("/competitions", {"id": f"eq.{competition_id}", "limit": 1})
        if not rows:
            return None
        r = rows[0]
        return Competition(id=r["id"], provider_id=r.get("provider_id",""), name=r["name"], country=r.get("country",""), season=r.get("season",""))

    def get_team(self, team_id: str) -> Team | None:
        rows = self._get("/teams", {"id": f"eq.{team_id}", "limit": 1})
        if not rows:
            return None
        r = rows[0]
        return Team(id=r["id"], provider_id=r.get("provider_id",""), name=r["name"], competition_id=r.get("competition_id",""))

    # --- Fixtures ---
    def upsert_fixtures(self, fixtures: list[Fixture]) -> None:
        for f in fixtures:
            row = {
                "id": f.id,
                "provider": "football",
                "provider_id": f.provider_id,
                "competition_id": f.competition_id,
                "home_team_id": f.home_team_id,
                "away_team_id": f.away_team_id,
                "kickoff_time": f.kickoff_time.isoformat(),
                "status": f.status.value,
                "home_score": f.home_score,
                "away_score": f.away_score,
            }
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    f"{self.base}/fixtures?on_conflict=id",
                    headers={**self.headers, "Prefer": "resolution=merge-duplicates,return=minimal"},
                    json=row,
                )
            if resp.status_code >= 400:
                raise RuntimeError(resp.text[:300])

    def list_fixtures(self, on_date: date | None = None) -> list[Fixture]:
        params: dict[str, Any] = {"select": "*", "order": "kickoff_time.asc"}
        if on_date:
            start = datetime.combine(on_date, datetime.min.time()).isoformat()
            end = datetime.combine(on_date, datetime.max.time()).isoformat()
            params["kickoff_time"] = f"gte.{start}"
            params["kickoff_time"] = f"gte.{start}"  # overwritten below
        # PostgREST can't pass same key twice via dict; build manually for date range.
        path = "/fixtures?select=*&order=kickoff_time.asc"
        if on_date:
            start = datetime.combine(on_date, datetime.min.time()).isoformat()
            end = datetime.combine(on_date, datetime.max.time()).isoformat()
            path += f"&kickoff_time=gte.{start}&kickoff_time=lte.{end}"
        rows = self._get(path)
        out = []
        for r in rows:
            out.append(Fixture(
                id=r["id"], provider_id=r.get("provider_id",""), home_team_id=r["home_team_id"], away_team_id=r["away_team_id"],
                competition_id=r["competition_id"], kickoff_time=_dt(r["kickoff_time"]) or datetime.utcnow(),
                status=FixtureStatus(r.get("status","scheduled")), home_score=r.get("home_score"), away_score=r.get("away_score"),
            ))
        return out

    def get_fixture(self, fixture_id: str) -> Fixture | None:
        rows = self._get("/fixtures", {"id": f"eq.{fixture_id}", "limit": 1})
        if not rows:
            return None
        r = rows[0]
        return Fixture(id=r["id"], provider_id=r.get("provider_id",""), home_team_id=r["home_team_id"], away_team_id=r["away_team_id"], competition_id=r["competition_id"], kickoff_time=_dt(r["kickoff_time"]) or datetime.utcnow(), status=FixtureStatus(r.get("status","scheduled")), home_score=r.get("home_score"), away_score=r.get("away_score"))

    def update_fixture_result(self, fixture_id: str, status: FixtureStatus, home_score: int | None, away_score: int | None) -> None:
        self._patch("/fixtures", {"status": status.value, "home_score": home_score, "away_score": away_score}, {"id": f"eq.{fixture_id}"})

    # --- Analyses / odds / selections (stored as JSON blobs for MVP pragmatism) ---
    def set_analysis(self, analysis: MatchAnalysis) -> None:
        row = {
            "fixture_id": analysis.fixture_id,
            "model_version": analysis.goal_expectancy.model_version if analysis.goal_expectancy else "poisson-v1",
            "status": analysis.status.value,
            "skip_reason": analysis.skip_reason,
            "payload_json": analysis.model_dump(mode="json"),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(
                f"{self.base}/analysis_results?on_conflict=fixture_id",
                headers={**self.headers, "Prefer": "resolution=merge-duplicates,return=minimal"},
                json=row,
            )
        if resp.status_code >= 400:
            raise RuntimeError(resp.text[:300])

    def get_analysis(self, fixture_id: str) -> MatchAnalysis | None:
        rows = self._get("/analysis_results", {"fixture_id": f"eq.{fixture_id}", "select": "payload_json", "limit": 1})
        if not rows or not rows[0].get("payload_json"):
            return None
        return MatchAnalysis.model_validate(rows[0]["payload_json"])

    def list_analyses(self) -> list[MatchAnalysis]:
        rows = self._get("/analysis_results", {"select": "payload_json"})
        return [MatchAnalysis.model_validate(r["payload_json"]) for r in rows if r.get("payload_json")]

    def save_odds(self, odds: list[MarketOdd]) -> None:
        for odd in odds:
            row = {
                "fixture_id": odd.fixture_id,
                "bookmaker": odd.bookmaker,
                "market": odd.market.value,
                "selection": odd.selection.value,
                "decimal_odds": odd.decimal_odds,
                "implied_probability": round(1.0 / odd.decimal_odds, 6)
                if odd.decimal_odds > 0
                else None,
                "captured_at": odd.captured_at.isoformat(),
            }
            # no unique constraint in base migration; insert (duplicates harmless for MVP) but try to avoid obvious dupes
            try:
                self._post("/market_odds", row, prefer="return=minimal")
            except RuntimeError:
                pass

    def list_odds(self, fixture_id: str) -> list[MarketOdd]:
        rows = self._get("/market_odds", {"fixture_id": f"eq.{fixture_id}", "select": "*", "order": "captured_at.desc"})
        return [MarketOdd(fixture_id=r["fixture_id"], bookmaker=r["bookmaker"], market=r["market"], selection=r["selection"], decimal_odds=float(r["decimal_odds"]), captured_at=_dt(r.get("captured_at")) or datetime.utcnow()) for r in rows]

    # selections/accumulators use in-memory-like storage tables not in original migration; store in automation-like generic table via JSON would be hacky.
    # For MVP we keep selections ephemeral by recomputing from analyses; store minimal records in dedicated tables if present.
    def set_selections(self, selections: list[SelectionCandidate]) -> None:
        # Store as JSON in a lightweight table name selection_snapshots if exists; else ignore (selections are recomputable).
        for s in selections:
            row = {"id": s.id, "fixture_id": s.fixture_id, "payload_json": s.model_dump(mode="json"), "kickoff_time": s.kickoff_time.isoformat()}
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    client.post(f"{self.base}/selection_snapshots?on_conflict=id", headers={**self.headers, "Prefer": "resolution=merge-duplicates,return=minimal"}, json=row)
            except Exception:
                return

    def list_selections(self, on_date: date | None = None) -> list[SelectionCandidate]:
        try:
            rows = self._get("/selection_snapshots", {"select": "payload_json"})
        except Exception:
            return []
        out = [SelectionCandidate.model_validate(r["payload_json"]) for r in rows if r.get("payload_json")]
        if on_date:
            out = [s for s in out if s.kickoff_time.date() == on_date]
        return out

    def save_accumulator(self, plan: AccumulatorPlan, stake: float) -> AccumulatorRecord:
        # Accumulator is not part of PRD v1; this keeps the scaffold's record contract
        # working when Supabase persistence is selected.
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
        try:
            row = {
                "id": record.id,
                "prediction_date": record.prediction_date.isoformat(),
                "payload_json": record.model_dump(mode="json"),
                "created_at": record.created_at.isoformat(),
            }
            with httpx.Client(timeout=self.timeout) as client:
                client.post(
                    f"{self.base}/accumulator_snapshots?on_conflict=id",
                    headers={**self.headers, "Prefer": "resolution=merge-duplicates,return=minimal"},
                    json=row,
                )
        except Exception:
            pass
        return record

    def list_accumulators(self) -> list[AccumulatorRecord]:
        try:
            rows = self._get("/accumulator_snapshots", {"select": "payload_json", "order": "created_at.desc"})
        except Exception:
            return []
        return [AccumulatorRecord.model_validate(r["payload_json"]) for r in rows if r.get("payload_json")]

    # --- Predictions (core) ---
    def save_predictions(self, predictions: list[PredictionRecord]) -> list[PredictionRecord]:
        saved: list[PredictionRecord] = []
        for p in predictions:
            fixture = self.get_fixture(p.fixture_id)
            kickoff_at = fixture.kickoff_time if fixture else p.predicted_at
            row = {
                "id": p.id,
                "prediction_date": p.prediction_date.isoformat(),
                "fixture_id": p.fixture_id,
                "market": p.market.value,
                "selection": p.selection.value,
                "bookmaker": p.bookmaker,
                "odds_decimal": p.odds,
                "implied_probability": round(1.0 / p.odds, 6) if p.odds > 0 else None,
                "fair_odds_decimal": p.fair_odds,
                "model_probability": p.estimated_probability,
                "confidence": p.confidence,
                "expected_value": round((p.estimated_probability * p.odds) - 1.0, 6),
                "model_version": p.model_version,
                "predicted_at": p.predicted_at.isoformat(),
                "kickoff_at": kickoff_at.isoformat(),
                "status": p.result_status.value,
                "is_sandbox": p.is_sandbox,
                "stake_kobo": p.stake_kobo,
                "actual_outcome": p.actual_outcome,
                "settled_at": p.settled_at.isoformat() if p.settled_at else None,
                "snapshot_json": p.model_dump(mode="json"),
            }
            # append-only / no duplicates by id
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    f"{self.base}/predictions?on_conflict=id",
                    headers={**self.headers, "Prefer": "resolution=ignore-duplicates,return=representation"},
                    json=row,
                )
            if resp.status_code >= 400:
                raise RuntimeError(resp.text[:300])
            data = resp.json() if resp.text else []
            if data:
                saved.append(p)
            else:
                # already existed
                pass
        return saved

    def list_predictions(self, filters: dict | None = None) -> list[PredictionRecord]:
        params = ["select=snapshot_json,prediction_date,status,market,model_version,fixture_id,is_sandbox", "order=predicted_at.desc"]
        filters = filters or {}
        if filters.get("date"):
            params.append(f"prediction_date=eq.{filters['date'].isoformat()}")
        if filters.get("result"):
            params.append(f"status=eq.{filters['result'].value}")
        if filters.get("market"):
            params.append(f"market=eq.{filters['market'].value}")
        if filters.get("model_version"):
            params.append(f"model_version=eq.{filters['model_version']}")
        path = "/predictions?" + "&".join(params)
        rows = self._get(path)
        out: list[PredictionRecord] = []
        for r in rows:
            snap = r.get("snapshot_json")
            if snap:
                try:
                    out.append(PredictionRecord.model_validate(snap))
                    continue
                except Exception:
                    pass
            # fallback minimal
            # skip malformed rows rather than lying
        return out

    def get_prediction(self, prediction_id: str) -> PredictionRecord | None:
        rows = self._get(
            "/predictions",
            {"id": f"eq.{prediction_id}", "select": "snapshot_json", "limit": 1},
        )
        if not rows or not rows[0].get("snapshot_json"):
            return None
        try:
            return PredictionRecord.model_validate(rows[0]["snapshot_json"])
        except Exception:
            return None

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
        patch = {
            "result_status": status.value,
            "actual_outcome": actual_outcome,
            "profit_loss_kobo": profit_loss_kobo,
            "settled_at": settled_at.isoformat(),
            "final_home_score": final_home_score,
            "final_away_score": final_away_score,
            "snapshot_json": updated.model_dump(mode="json"),
        }
        self._patch("/predictions", patch, {"id": f"eq.{prediction_id}"})
        return updated

    def update_prediction_result(self, prediction_id: str, status: ResultStatus, actual_outcome: bool | None, settled_at: datetime | None = None) -> PredictionRecord | None:
        # fetch snapshot, update only settlement fields, persist snapshot too (keeps API shape)
        existing = self.get_prediction(prediction_id)
        if existing is None:
            return None
        derived_profit = 0
        if status == ResultStatus.WON:
            derived_profit = round(existing.stake_kobo * (existing.odds - 1.0))
        elif status == ResultStatus.LOST:
            derived_profit = -existing.stake_kobo
        return self.settle_prediction(
            prediction_id=prediction_id,
            status=status,
            actual_outcome=actual_outcome,
            profit_loss_kobo=derived_profit,
            settled_at=settled_at or datetime.now(UTC).replace(tzinfo=None),
            final_home_score=existing.final_home_score,
            final_away_score=existing.final_away_score,
        )

    def clear_sandbox_predictions(self) -> int:
        # delete sandbox rows
        rows = self._get("/predictions", {"is_sandbox": "eq.true", "select": "id"})
        if not rows:
            return 0
        self._delete("/predictions", {"is_sandbox": "eq.true"})
        return len(rows)

    # --- automation runs ---
    def save_automation_run(self, run: AutomationRunRecord) -> None:
        row = {
            "id": run.id,
            "job_type": run.job_type,
            "target_date": run.target_date.isoformat(),
            "started_at": run.started_at.isoformat(),
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
            "status": run.status,
            "fixtures_fetched": run.fixtures_fetched,
            "fixtures_analysed": run.fixtures_analysed,
            "fixtures_skipped": run.fixtures_skipped,
            "predictions_logged": run.predictions_logged,
            "predictions_settled": run.predictions_settled,
            "error_summary": run.error_summary,
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(
                f"{self.base}/automation_runs?on_conflict=id",
                headers={**self.headers, "Prefer": "resolution=merge-duplicates,return=minimal"},
                json=row,
            )
        if resp.status_code >= 400:
            # If table missing required columns in older schema, fail loudly.
            raise RuntimeError(resp.text[:300])

    def list_automation_runs(self, limit: int = 30) -> list[AutomationRunRecord]:
        rows = self._get("/automation_runs", {"select": "*", "order": "started_at.desc", "limit": limit})
        out = []
        for r in rows:
            out.append(AutomationRunRecord(
                id=r["id"], job_type=r.get("job_type","daily_sync"), target_date=_d(r.get("target_date")) or date.today(),
                started_at=_dt(r.get("started_at")) or datetime.utcnow(), finished_at=_dt(r.get("finished_at")),
                status=r.get("status","success"), fixtures_fetched=r.get("fixtures_fetched",0), fixtures_analysed=r.get("fixtures_analysed",0),
                fixtures_skipped=r.get("fixtures_skipped",0), predictions_logged=r.get("predictions_logged",0), predictions_settled=r.get("predictions_settled",0),
                error_summary=r.get("error_summary"),
            ))
        return out
