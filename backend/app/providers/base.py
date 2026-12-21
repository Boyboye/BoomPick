"""Provider interface. The rest of the app depends only on this abstraction."""

from abc import ABC, abstractmethod
from datetime import date

from ..domain.models import Competition, Fixture, MarketOdd, Team


class ProviderError(RuntimeError):
    """Raised when a provider cannot satisfy a request."""


class FootballProvider(ABC):
    name: str = "base"

    @abstractmethod
    def get_competitions(self) -> list[Competition]: ...

    @abstractmethod
    def get_teams(self, competition_id: str) -> list[Team]: ...

    @abstractmethod
    def get_fixtures(self, on_date: date) -> list[Fixture]: ...

    @abstractmethod
    def get_finished_fixtures(self, team_id: str, before: date, limit: int) -> list[Fixture]: ...

    @abstractmethod
    def get_head_to_head(
        self, home_team_id: str, away_team_id: str, limit: int
    ) -> list[Fixture]: ...

    @abstractmethod
    def get_odds(self, fixture_id: str) -> list[MarketOdd]: ...

    def get_fixture_result(self, fixture: Fixture) -> Fixture | None:
        """Fetch updated match status and final scores for settlement."""
        return None

    def get_standings(self, competition_id: str) -> list[dict]:
        """Optional in v1; providers without standings simply return no data."""
        return []

    def get_team_news(self, team_id: str) -> list[dict]:
        """Optional in v1; absence must be disclosed, never invented."""
        return []
