"""Storage interface. Implemented by InMemory, SQLite, and Supabase repositories."""

from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any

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


class Repository(ABC):
    name: str = "base"

    @abstractmethod
    def ensure_reference_data(self, competitions: list[Competition], teams: list[Team]) -> None: ...

    @abstractmethod
    def get_competition(self, competition_id: str) -> Competition | None: ...

    @abstractmethod
    def get_team(self, team_id: str) -> Team | None: ...

    @abstractmethod
    def upsert_fixtures(self, fixtures: list[Fixture]) -> None: ...

    @abstractmethod
    def list_fixtures(self, on_date: date | None = None) -> list[Fixture]: ...

    @abstractmethod
    def get_fixture(self, fixture_id: str) -> Fixture | None: ...

    @abstractmethod
    def update_fixture_result(
        self,
        fixture_id: str,
        status: FixtureStatus,
        home_score: int | None,
        away_score: int | None,
    ) -> Fixture | None: ...

    @abstractmethod
    def set_analysis(self, analysis: MatchAnalysis) -> None: ...

    @abstractmethod
    def get_analysis(self, fixture_id: str) -> MatchAnalysis | None: ...

    @abstractmethod
    def list_analyses(self) -> list[MatchAnalysis]: ...

    @abstractmethod
    def save_odds(self, odds: list[MarketOdd]) -> None: ...

    @abstractmethod
    def list_odds(self, fixture_id: str) -> list[MarketOdd]: ...

    @abstractmethod
    def set_selections(self, selections: list[SelectionCandidate]) -> None: ...

    @abstractmethod
    def list_selections(self, on_date: date | None = None) -> list[SelectionCandidate]: ...

    @abstractmethod
    def save_accumulator(self, plan: AccumulatorPlan, stake: float) -> AccumulatorRecord: ...

    @abstractmethod
    def list_accumulators(self) -> list[AccumulatorRecord]: ...

    @abstractmethod
    def save_predictions(self, predictions: list[PredictionRecord]) -> int: ...

    @abstractmethod
    def list_predictions(self, filters: dict[str, Any] | None = None) -> list[PredictionRecord]: ...

    @abstractmethod
    def get_prediction(self, prediction_id: str) -> PredictionRecord | None: ...

    @abstractmethod
    def settle_prediction(
        self,
        prediction_id: str,
        status: ResultStatus,
        actual_outcome: bool | None,
        profit_loss_kobo: int,
        settled_at: datetime,
        final_home_score: int | None = None,
        final_away_score: int | None = None,
    ) -> PredictionRecord | None: ...

    @abstractmethod
    def update_prediction_result(
        self, prediction_id: str, status: ResultStatus, actual_outcome: bool | None
    ) -> PredictionRecord | None: ...

    @abstractmethod
    def clear_sandbox_predictions(self) -> int: ...

    @abstractmethod
    def save_automation_run(self, run: AutomationRunRecord) -> AutomationRunRecord: ...

    @abstractmethod
    def list_automation_runs(self, limit: int = 30) -> list[AutomationRunRecord]: ...
