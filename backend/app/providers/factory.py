"""Choose the provider from settings. Secrets are never exposed to the frontend."""

from ..config import Settings
from .api_football import ApiFootballProvider
from .base import FootballProvider
from .mock import MockFootballProvider


def create_provider(settings: Settings) -> FootballProvider:
    if (
        settings.football_provider.lower() in {"api-football", "api_football"}
        and settings.api_football_key
    ):
        return ApiFootballProvider(
            api_key=settings.api_football_key,
            host=settings.api_football_host,
            base_url=settings.api_football_base_url,
            timeout=settings.api_timeout_seconds,
            league_ids=settings.api_football_league_ids,
            season=settings.api_football_season,
        )
    return MockFootballProvider()
