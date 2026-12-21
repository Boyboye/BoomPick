"""Central configuration. All secrets come from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BoomPick API"
    version: str = "0.2.0"
    model_version: str = "poisson-v1"

    # Authentication.
    # - "supabase": verify Supabase access tokens (recommended for hosted MVP)
    # - "local": legacy founder email/password signed cookie (local fallback)
    auth_mode: str = "local"
    auth_enabled: bool = True
    founder_email: str = "founder@boompick.local"
    founder_password: str = "boompick-dev"
    founder_password_hash: str | None = None
    auth_secret: str = "boompick-dev-secret-change-in-production"
    cron_secret: str | None = None
    session_ttl_seconds: int = 60 * 60 * 24 * 14
    cookie_secure: bool = False

    # Persistence: "auto" (supabase if configured, else sqlite), "sqlite", "memory", "supabase".
    repository_backend: str = "auto"
    database_path: str = "data/boompick.db"

    # "mock" makes the whole app runnable without credentials.
    # "api-football" uses the real provider adapter.
    football_provider: str = "mock"
    api_football_key: str | None = None
    api_football_host: str = "v3.football.api-sports.io"
    api_football_base_url: str = "https://v3.football.api-sports.io"
    api_timeout_seconds: float = 15.0
    # Restrict API-Football to the top 9 European domestic leagues by default.
    # ID mapping: EPL 39, La Liga 140, Serie A 135, Bundesliga 78, Ligue 1 61,
    # Eredivisie 88, Primeira Liga 94, Scottish Premiership 179, Belgian Pro League 144.
    api_football_league_ids: list[int] = [39, 140, 135, 78, 61, 88, 94, 179, 144]
    api_football_season: int | None = None  # defaults to current year when unset

    # Selection / accumulator rules.
    target_odds: float = 5.0
    odds_tolerance: float = 0.5
    min_selection_probability: float = 0.45
    min_expected_value: float = 0.02
    min_confidence: float = 0.60
    max_accumulator_legs: int = 5
    default_stake: float = 10.0
    default_stake_kobo: int = 100000  # NGN 1,000 in whole kobo
    min_sample_size: int = 100

    # Empty list means "all competitions". Restrict for the MVP.
    allowed_competition_ids: list[str] = []

    cors_origins: list[str] = ["http://localhost:3000"]

    # Supabase (Postgres + Auth).
    supabase_url: str | None = None
    supabase_service_key: str | None = None
    # Optional anon key exposed to frontend via NEXT_PUBLIC_* env.
    supabase_anon_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
