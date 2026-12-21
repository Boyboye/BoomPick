"""API-Football adapter.

The MVP uses the free tier, so every call is deliberate and results are
cached by the service layer. This adapter converts provider payloads into the
same domain models as the mock provider. It is inert without an API key.
"""

import time
from datetime import UTC, date, datetime
from typing import Any

import httpx

from ..domain.enums import FixtureStatus, Market, SelectionName
from ..domain.models import Competition, Fixture, MarketOdd, Team
from .base import FootballProvider, ProviderError

_STATUS_MAP = {
    "NS": FixtureStatus.SCHEDULED,
    "TBD": FixtureStatus.SCHEDULED,
    "1H": FixtureStatus.LIVE,
    "HT": FixtureStatus.LIVE,
    "2H": FixtureStatus.LIVE,
    "ET": FixtureStatus.LIVE,
    "PEN": FixtureStatus.LIVE,
    "FT": FixtureStatus.FINISHED,
    "AET": FixtureStatus.FINISHED,
    "PST": FixtureStatus.POSTPONED,
    "CANC": FixtureStatus.CANCELLED,
    "ABD": FixtureStatus.FINISHED,
}

_BET_MAP = {
    "match winner": Market.MATCH_RESULT,
    "1x2": Market.MATCH_RESULT,
    "double chance": Market.DOUBLE_CHANCE,
    "over/under 1.5": Market.OVER_1_5,
    "over 1.5 goals": Market.OVER_1_5,
    "over/under 2.5": Market.OVER_2_5,
    "over 2.5 goals": Market.OVER_2_5,
    "goals over/under 2.5": Market.OVER_2_5,
    "over/under 3.5": Market.OVER_3_5,
    "goals over/under 3.5": Market.OVER_3_5,
    "both teams score": Market.BTTS,
    "draw no bet": Market.DRAW_NO_BET,
}

_SELECTION_MAP = {
    "home": SelectionName.HOME,
    "1": SelectionName.HOME,
    "draw": SelectionName.DRAW,
    "x": SelectionName.DRAW,
    "away": SelectionName.AWAY,
    "2": SelectionName.AWAY,
    "home/draw": SelectionName.HOME_OR_DRAW,
    "1x": SelectionName.HOME_OR_DRAW,
    "draw/away": SelectionName.DRAW_OR_AWAY,
    "x2": SelectionName.DRAW_OR_AWAY,
    "home/away": SelectionName.HOME_OR_AWAY,
    "12": SelectionName.HOME_OR_AWAY,
    "over 1.5": SelectionName.OVER,
    "under 1.5": SelectionName.UNDER,
    "over 2.5": SelectionName.OVER,
    "under 2.5": SelectionName.UNDER,
    "over 3.5": SelectionName.OVER,
    "under 3.5": SelectionName.UNDER,
    "yes": SelectionName.YES,
    "no": SelectionName.NO,
}

# Top 9 European domestic leagues (API-Football league IDs). Default MVP scope.
# EPL, La Liga, Serie A, Bundesliga, Ligue 1, Eredivisie,
# Primeira Liga, Scottish Premiership, Belgian Pro League.
DEFAULT_TOP_EURO_LEAGUE_IDS = [39, 140, 135, 78, 61, 88, 94, 179, 144]


class ApiFootballProvider(FootballProvider):
    name = "api-football"

    def __init__(
        self,
        api_key: str,
        host: str = "v3.football.api-sports.io",
        base_url: str = "https://v3.football.api-sports.io",
        timeout: float = 15.0,
        league_ids: list[int] | None = None,
        season: int | None = None,
    ) -> None:
        self.api_key = api_key
        self.host = host
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.league_ids = league_ids or DEFAULT_TOP_EURO_LEAGUE_IDS
        self.season = season or date.today().year
        # Small in-process cache to protect the free-tier daily quota.
        self._cache: dict[tuple[str, Any], tuple[float, Any]] = {}

    def _cached(self, key: tuple[str, Any], ttl_seconds: float, loader):
        now = time.monotonic()
        hit = self._cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
        value = loader()
        self._cache[key] = (now + ttl_seconds, value)
        return value

    @property
    def _headers(self) -> dict[str, str]:
        # API-Sports supports either host+key pair or direct key header.
        return {"x-apisports-key": self.api_key}

    def _get(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(
                    f"{self.base_url}{path}",
                    params=params,
                    headers=self._headers,
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError(f"API-Football request failed: {exc}") from exc
        payload = response.json()
        if payload.get("errors"):
            # API-Football sometimes returns errors as dict/list; surface plainly.
            raise ProviderError(f"API-Football error: {payload['errors']}")
        return payload.get("response") or []

    @staticmethod
    def _parse_datetime(value: str | None) -> datetime:
        if not value:
            return datetime.now(UTC).replace(tzinfo=None)
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(UTC).replace(tzinfo=None)

    @staticmethod
    def _scores(fixture: dict) -> tuple[int | None, int | None]:
        goals = fixture.get("goals") or {}
        return goals.get("home"), goals.get("away")

    def _allowed_league_ids(self) -> list[int]:
        return self.league_ids or DEFAULT_TOP_EURO_LEAGUE_IDS

    def get_competitions(self) -> list[Competition]:
        return self._cached(("competitions", None), 3600.0, self._load_competitions)

    def _load_competitions(self) -> list[Competition]:
        # Restrict to configured top European leagues to control API usage/cost.
        result: list[Competition] = []
        for league_id in self._allowed_league_ids():
            items = self._get("/leagues", {"id": league_id, "current": "true"})
            if not items:
                items = self._get("/leagues", {"id": league_id})
            for item in items:
                league = item.get("league") or {}
                country = item.get("country") or {}
                seasons = item.get("seasons") or []
                season = str(self.season)
                if seasons:
                    current = next((s for s in seasons if s.get("current")), seasons[-1])
                    season = str(current.get("year", season))
                result.append(
                    Competition(
                        id=f"c{league.get('id', league_id)}",
                        provider_id=str(league.get("id", league_id)),
                        name=str(league.get("name", f"League {league_id}")),
                        country=str(country.get("name", "Unknown")),
                        season=season,
                    )
                )
        seen: set[str] = set()
        unique: list[Competition] = []
        for comp in result:
            if comp.id in seen:
                continue
            seen.add(comp.id)
            unique.append(comp)
        return unique

    def get_teams(self, competition_id: str) -> list[Team]:
        return self._cached(("teams", competition_id), 3600.0, lambda: self._load_teams(competition_id))

    def _load_teams(self, competition_id: str) -> list[Team]:
        provider_league_id = competition_id.removeprefix("c")
        result: list[Team] = []
        for item in self._get("/teams", {"league": provider_league_id, "season": self.season}):
            team = item.get("team") or {}
            if not team.get("id"):
                continue
            result.append(
                Team(
                    id=f"t{team['id']}",
                    provider_id=str(team["id"]),
                    name=str(team.get("name", "Unknown")),
                    competition_id=competition_id,
                )
            )
        return result

    def _parse_fixture(self, item: dict) -> Fixture | None:
        fixture = item.get("fixture") or {}
        teams = item.get("teams") or {}
        league = item.get("league") or {}
        home = teams.get("home") or {}
        away = teams.get("away") or {}
        if not fixture.get("id") or not home.get("id") or not away.get("id"):
            return None
        home_score, away_score = self._scores(fixture)
        short_status = (fixture.get("status") or {}).get("short") or "NS"
        return Fixture(
            id=f"f{fixture['id']}",
            provider_id=str(fixture["id"]),
            home_team_id=f"t{home['id']}",
            away_team_id=f"t{away['id']}",
            competition_id=f"c{league.get('id', 0)}",
            kickoff_time=self._parse_datetime(fixture.get("date")),
            status=_STATUS_MAP.get(short_status, FixtureStatus.SCHEDULED),
            home_score=home_score,
            away_score=away_score,
        )

    def get_fixtures(self, on_date: date) -> list[Fixture]:
        return self._cached(("fixtures", on_date), 1800.0, lambda: self._load_fixtures(on_date))

    def _load_fixtures(self, on_date: date) -> list[Fixture]:
        # Query per configured league to avoid pulling worldwide fixtures.
        fixtures: list[Fixture] = []
        allowed = set(self._allowed_league_ids())
        for league_id in self._allowed_league_ids():
            items = self._get(
                "/fixtures",
                {"date": on_date.isoformat(), "league": league_id, "season": self.season},
            )
            for item in items:
                parsed = self._parse_fixture(item)
                if parsed is None:
                    continue
                try:
                    lid = int(parsed.competition_id.removeprefix("c"))
                except ValueError:
                    continue
                if lid in allowed:
                    fixtures.append(parsed)
        by_id: dict[str, Fixture] = {f.id: f for f in fixtures}
        return list(by_id.values())

    def get_fixture_result(self, fixture: Fixture) -> Fixture | None:
        return self._cached(
            ("fixture_result", fixture.provider_id),
            1800.0,
            lambda: self._load_fixture_result(fixture),
        )

    def _load_fixture_result(self, fixture: Fixture) -> Fixture | None:
        items = self._get("/fixtures", {"id": fixture.provider_id})
        if not items:
            return None
        result = self._parse_fixture(items[0])
        # Don't cache unfinished results; settlement should retry later.
        if result and result.status != FixtureStatus.FINISHED:
            self._cache.pop(("fixture_result", fixture.provider_id), None)
        return result

    def get_finished_fixtures(self, team_id: str, before: date, limit: int) -> list[Fixture]:
        return self._cached(
            ("history", team_id, before, limit),
            3600.0,
            lambda: self._load_finished_fixtures(team_id, before, limit),
        )

    def _load_finished_fixtures(self, team_id: str, before: date, limit: int) -> list[Fixture]:
        start = before.replace(year=before.year - 1)
        items = self._get(
            "/fixtures",
            {
                "team": team_id.removeprefix("t"),
                "from": start.isoformat(),
                "to": before.isoformat(),
                "last": str(min(limit, 40)),
                "status": "FT",
            },
        )
        fixtures = [self._parse_fixture(item) for item in items]
        return [
            f
            for f in fixtures
            if f and f.status == FixtureStatus.FINISHED and f.home_score is not None
        ][-limit:]

    def get_head_to_head(self, home_team_id: str, away_team_id: str, limit: int) -> list[Fixture]:
        return self._cached(
            ("h2h", home_team_id, away_team_id, limit),
            3600.0,
            lambda: self._load_head_to_head(home_team_id, away_team_id, limit),
        )

    def _load_head_to_head(self, home_team_id: str, away_team_id: str, limit: int) -> list[Fixture]:
        pair = f"{home_team_id.removeprefix('t')}-{away_team_id.removeprefix('t')}"
        items = self._get("/fixtures", {"h2h": pair, "last": str(min(limit, 15))})
        return [
            parsed
            for item in items
            if (parsed := self._parse_fixture(item)) is not None
            and parsed.status == FixtureStatus.FINISHED
        ][-limit:]

    def get_odds(self, fixture_id: str) -> list[MarketOdd]:
        return self._cached(("odds", fixture_id), 1800.0, lambda: self._load_odds(fixture_id))

    def _load_odds(self, fixture_id: str) -> list[MarketOdd]:
        # Odds endpoint can be expensive / plan-limited; fail soft.
        try:
            items = self._get("/odds", {"fixture": fixture_id.removeprefix("f")})
        except ProviderError:
            return []
        if not items:
            return []
        captured_at = datetime.now(UTC).replace(tzinfo=None)
        odds: list[MarketOdd] = []
        for bookmaker in items[0].get("bookmakers") or []:
            bookmaker_name = str(bookmaker.get("name", "unknown"))
            for bet in bookmaker.get("bets") or []:
                market = _BET_MAP.get(str(bet.get("name", "")).lower().strip())
                if market is None:
                    continue
                for value in bet.get("values") or []:
                    raw = str(value.get("value", "")).lower().strip()
                    selection = _SELECTION_MAP.get(raw)
                    # Handle "Over 2.5"/"Under 2.5" style values for generic OU markets.
                    if selection is None:
                        if raw.startswith("over"):
                            selection = SelectionName.OVER
                        elif raw.startswith("under"):
                            selection = SelectionName.UNDER
                    if selection is None:
                        continue
                    try:
                        decimal_odds = float(value.get("odd"))
                    except (TypeError, ValueError):
                        continue
                    odds.append(
                        MarketOdd(
                            fixture_id=fixture_id,
                            bookmaker=bookmaker_name,
                            market=market,
                            selection=selection,
                            decimal_odds=decimal_odds,
                            captured_at=captured_at,
                        )
                    )
        return odds
