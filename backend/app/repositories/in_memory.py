"""In-memory repository used for local tests and ephemeral runs.

Writes are snapshots: predictions and odds are never silently overwritten.
"""

from datetime import UTC, date, datetime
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


class InMemoryRepository(Repository):
    name = "in_memory"

    def __init__(self) -> None:
        self._competitions: dict[str, Competition] = {}
        self._teams: dict[str, Team] = {}
        self._fixtures: dict[str, Fixture] = {}
        self._analyses: dict[str, MatchAnalysis] = {}
        self._odds: dict[str, list[MarketOdd]] = {}
        self._selections: dict[str, SelectionCandidate] = {}
        self._accumulators: dict[str, AccumulatorRecord] = {}
        self._predictions: dict[str, PredictionRecord] = {}
        self._automation_runs: dict[str, AutomationRunRecord] = {}

    def ensure_reference_data(self, competitions: list[Competition], teams: list[Team]) -> None:
        for competition in competitions:
            self._competitions.setdefault(competition.id, competition)
        for team in teams:
            self._teams.setdefault(team.id, team)

    def get_competition(self, competition_id: str) -> Competition | None:
        return self._competitions.get(competition_id)

    def get_team(self, team_id: str) -> Team | None:
        return self._teams.get(team_id)

    def upsert_fixtures(self, fixtures: list[Fixture]) -> None:
        for fixture in fixtures:
            self._fixtures[fixture.id] = fixture

    def list_fixtures(self, on_date: date | None = None) -> list[Fixture]:
        items = list(self._fixtures.values())
        if on_date is not None:
            items = [f for f in items if f.kickoff_time.date() == on_date]
        return sorted(items, key=lambda f: f.kickoff_time)

    def get_fixture(self, fixture_id: str) -> Fixture | None:
        return self._fixtures.get(fixture_id)

    def update_fixture_result(
        self,
        fixture_id: str,
        status: FixtureStatus,
        home_score: int | None,
        away_score: int | None,
    ) -> Fixture | None:
        existing = self._fixtures.get(fixture_id)
        if existing is None:
            return None
        updated = existing.model_copy(
            update={"status": status, "home_score": home_score, "away_score": away_score}
        )
        self._fixtures[fixture_id] = updated
        return updated

    def set_analysis(self, analysis: MatchAnalysis) -> None:
        self._analyses[analysis.fixture_id] = analysis

    def get_analysis(self, fixture_id: str) -> MatchAnalysis | None:
        return self._analyses.get(fixture_id)

    def list_analyses(self) -> list[MatchAnalysis]:
        return list(self._analyses.values())

    def save_odds(self, odds: list[MarketOdd]) -> None:
        for odd in odds:
            bucket = self._odds.setdefault(odd.fixture_id, [])
            # Replace latest odd for the same (bookmaker, market, selection) or append.
            bucket = [
                o
                for o in bucket
                if not (
                    o.bookmaker == odd.bookmaker
                    and o.market == odd.market
                    and o.selection == odd.selection
                )
            ]
            bucket.append(odd)
            self._odds[odd.fixture_id] = bucket

    def list_odds(self, fixture_id: str) -> list[MarketOdd]:
        return list(self._odds.get(fixture_id, []))

    def set_selections(self, selections: list[SelectionCandidate]) -> None:
        for selection in selections:
            self._selections[selection.id] = selection

    def list_selections(self, on_date: date | None = None) -> list[SelectionCandidate]:
        items = list(self._selections.values())
        if on_date is not None:
            items = [item for item in items if item.kickoff_time.date() == on_date]
        return items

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
        self._accumulators[record.id] = record
        return record

    def list_accumulators(self) -> list[AccumulatorRecord]:
        return sorted(self._accumulators.values(), key=lambda a: a.created_at, reverse=True)

    def save_predictions(self, predictions: list[PredictionRecord]) -> int:
        added = 0
        for prediction in predictions:
            if prediction.id not in self._predictions:
                self._predictions[prediction.id] = prediction
                added += 1
        return added

    def list_predictions(self, filters: dict[str, Any] | None = None) -> list[PredictionRecord]:
        items = list(self._predictions.values())
        filters = filters or {}
        if value := filters.get("date"):
            items = [p for p in items if p.prediction_date == value]
        if value := filters.get("result"):
            items = [p for p in items if p.result_status == value]
        if value := filters.get("market"):
            items = [p for p in items if p.market == value]
        if value := filters.get("model_version"):
            items = [p for p in items if p.model_version == value]
        return sorted(items, key=lambda p: p.predicted_at, reverse=True)

    def get_prediction(self, prediction_id: str) -> PredictionRecord | None:
        return self._predictions.get(prediction_id)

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
        existing = self._predictions.get(prediction_id)
        if existing is None:
            return None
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
        self._predictions[prediction_id] = updated
        return updated

    def update_prediction_result(
        self, prediction_id: str, status: ResultStatus, actual_outcome: bool | None
    ) -> PredictionRecord | None:
        existing = self._predictions.get(prediction_id)
        if existing is None:
            return None
        if status == ResultStatus.WON:
            pnl = round(existing.stake_kobo * (existing.odds - 1.0))
        elif status == ResultStatus.LOST:
            pnl = -existing.stake_kobo
        elif status in {ResultStatus.VOID, ResultStatus.POSTPONED, ResultStatus.ABANDONED}:
            pnl = 0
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
        sandbox_ids = [pid for pid, p in self._predictions.items() if p.is_sandbox]
        for pid in sandbox_ids:
            del self._predictions[pid]
        return len(sandbox_ids)

    def save_automation_run(self, run: AutomationRunRecord) -> AutomationRunRecord:
        self._automation_runs[run.id] = run
        return run

    def list_automation_runs(self, limit: int = 30) -> list[AutomationRunRecord]:
        runs = sorted(self._automation_runs.values(), key=lambda r: r.started_at, reverse=True)
        return runs[:limit]
