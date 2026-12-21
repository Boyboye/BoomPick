"""Deterministic mock provider.

Makes the entire application runnable without an API key. Data is seeded from
string hashes so repeated runs produce stable predictions, which is essential
for testing the optimiser and the UI states.
"""

from datetime import date, datetime, time, timedelta
from hashlib import md5

import numpy as np

from ..domain.enums import FixtureStatus
from ..domain.markets import market_probabilities
from ..domain.models import Competition, Fixture, MarketOdd, Team
from ..domain.poisson import build_score_matrix
from .base import FootballProvider

SEASON = "2026/2027"

COMPETITIONS = [
    Competition(
        id="c1", provider_id="comp-1", name="Premier League", country="England", season=SEASON
    ),
    Competition(id="c2", provider_id="comp-2", name="La Liga", country="Spain", season=SEASON),
    Competition(id="c3", provider_id="comp-3", name="Serie A", country="Italy", season=SEASON),
]

# attack = expected goals scored, defence = expected goals conceded (per match)
TEAMS = [
    Team(id="t1", provider_id="team-1", name="Arsenal", competition_id="c1"),
    Team(id="t2", provider_id="team-2", name="Liverpool", competition_id="c1"),
    Team(id="t3", provider_id="team-3", name="Chelsea", competition_id="c1"),
    Team(id="t4", provider_id="team-4", name="Brighton", competition_id="c1"),
    Team(id="t5", provider_id="team-5", name="Real Madrid", competition_id="c2"),
    Team(id="t6", provider_id="team-6", name="Barcelona", competition_id="c2"),
    Team(id="t7", provider_id="team-7", name="Atletico Madrid", competition_id="c2"),
    Team(id="t8", provider_id="team-8", name="Real Betis", competition_id="c2"),
    Team(id="t9", provider_id="team-9", name="Inter", competition_id="c3"),
    Team(id="t10", provider_id="team-10", name="AC Milan", competition_id="c3"),
    Team(id="t11", provider_id="team-11", name="Napoli", competition_id="c3"),
    Team(id="t12", provider_id="team-12", name="Lazio", competition_id="c3"),
]

STRENGTHS = {
    "t1": (1.75, 0.85),
    "t2": (1.60, 0.95),
    "t3": (1.35, 1.05),
    "t4": (1.15, 1.25),
    "t5": (1.70, 0.90),
    "t6": (1.60, 1.00),
    "t7": (1.30, 1.00),
    "t8": (1.10, 1.30),
    "t9": (1.65, 0.90),
    "t10": (1.45, 1.00),
    "t11": (1.30, 1.10),
    "t12": (1.10, 1.25),
}

PAIRINGS = [
    ("c1", "t1", "t4"),
    ("c1", "t2", "t3"),
    ("c1", "t1", "t2"),
    ("c2", "t5", "t8"),
    ("c2", "t6", "t7"),
    ("c2", "t5", "t6"),
    ("c3", "t9", "t12"),
    ("c3", "t10", "t11"),
]

TEAM_BY_ID = {team.id: team for team in TEAMS}
COMP_BY_ID = {competition.id: competition for competition in COMPETITIONS}


def _seed(value: str) -> int:
    return int(md5(value.encode("utf-8")).hexdigest()[:8], 16)


def _team_strength(team_id: str) -> tuple[float, float]:
    return STRENGTHS[team_id]


def _kickoff(on_date: date, index: int) -> datetime:
    return datetime.combine(on_date, time(12, 0)) + timedelta(minutes=index * 75)


def _generated_history(team_id: str, before: date, count: int = 20) -> list[Fixture]:
    """Generate stable, opponent-varied past results for a team."""
    competition_id = TEAM_BY_ID[team_id].competition_id
    opponents = [t.id for t in TEAMS if t.competition_id == competition_id and t.id != team_id]
    rng = np.random.default_rng(_seed(f"{team_id}-history"))
    attack, defence = _team_strength(team_id)
    history: list[Fixture] = []

    for i in range(count):
        opponent_id = opponents[i % len(opponents)]
        opp_attack, _ = _team_strength(opponent_id)
        is_home = i % 2 == 0
        lambda_for = attack * (1.0 if is_home else 0.85)
        lambda_against = opp_attack * (0.85 if is_home else 1.0) * (defence / 1.05)
        goals_for = int(rng.poisson(np.clip(lambda_for, 0.2, 5.0)))
        goals_against = int(rng.poisson(np.clip(lambda_against, 0.2, 5.0)))
        match_date = before - timedelta(days=7 * (i + 1))
        home_id, away_id = (team_id, opponent_id) if is_home else (opponent_id, team_id)
        home_score, away_score = (
            (goals_for, goals_against) if is_home else (goals_against, goals_for)
        )
        history.append(
            Fixture(
                id=f"hist-{team_id}-{i}",
                provider_id=f"hist-{team_id}-{i}",
                home_team_id=home_id,
                away_team_id=away_id,
                competition_id=competition_id,
                kickoff_time=datetime.combine(match_date, time(15, 0)),
                status=FixtureStatus.FINISHED,
                home_score=home_score,
                away_score=away_score,
            )
        )
    return sorted(history, key=lambda f: f.kickoff_time, reverse=True)


class MockFootballProvider(FootballProvider):
    name = "mock"

    def get_competitions(self) -> list[Competition]:
        return list(COMPETITIONS)

    def get_teams(self, competition_id: str) -> list[Team]:
        return [team for team in TEAMS if team.competition_id == competition_id]

    def get_fixtures(self, on_date: date) -> list[Fixture]:
        fixtures: list[Fixture] = []
        for index, (competition_id, home_id, away_id) in enumerate(PAIRINGS):
            fixtures.append(
                Fixture(
                    id=f"mock-{on_date.isoformat()}-{index + 1}",
                    provider_id=f"mock-{on_date.isoformat()}-{index + 1}",
                    home_team_id=home_id,
                    away_team_id=away_id,
                    competition_id=competition_id,
                    kickoff_time=_kickoff(on_date, index),
                    status=FixtureStatus.SCHEDULED,
                )
            )
        return fixtures

    def get_fixture_result(self, fixture: Fixture) -> Fixture | None:
        """Return deterministic completed score once a mock fixture's kickoff has passed."""
        try:
            index = int(fixture.id.rsplit("-", 1)[1]) - 1
            _competition_id, home_id, away_id = PAIRINGS[index]
        except (ValueError, IndexError):
            return None
        rng = np.random.default_rng(_seed(f"result-{fixture.id}"))
        home_attack, home_defence = _team_strength(home_id)
        away_attack, away_defence = _team_strength(away_id)
        home_lambda = 1.50 * (home_attack / 1.35) * (away_defence / 1.05)
        away_lambda = 1.25 * (away_attack / 1.35) * (home_defence / 1.05)
        return fixture.model_copy(
            update={
                "status": FixtureStatus.FINISHED,
                "home_score": int(rng.poisson(np.clip(home_lambda, 0.2, 5.0))),
                "away_score": int(rng.poisson(np.clip(away_lambda, 0.2, 5.0))),
            }
        )

    def get_finished_fixtures(self, team_id: str, before: date, limit: int) -> list[Fixture]:
        cutoff = datetime.combine(before, time(23, 59))
        return [f for f in _generated_history(team_id, before) if f.kickoff_time < cutoff][:limit]

    def get_head_to_head(self, home_team_id: str, away_team_id: str, limit: int) -> list[Fixture]:
        rng = np.random.default_rng(_seed(f"h2h-{home_team_id}-{away_team_id}"))
        home_attack, home_defence = _team_strength(home_team_id)
        away_attack, away_defence = _team_strength(away_team_id)
        meetings: list[Fixture] = []
        for i in range(6):
            is_home = i % 2 == 0
            lambda_home = (
                1.5 * (home_attack / 1.35) * (away_defence / 1.05) * (1.0 if is_home else 0.85)
            )
            lambda_away = (
                1.25 * (away_attack / 1.35) * (home_defence / 1.05) * (0.85 if is_home else 1.0)
            )
            hs = int(rng.poisson(np.clip(lambda_home, 0.2, 5.0)))
            as_ = int(rng.poisson(np.clip(lambda_away, 0.2, 5.0)))
            match_date = date.today() - timedelta(days=365 * ((i // 2) + 1))
            meetings.append(
                Fixture(
                    id=f"h2h-{home_team_id}-{away_team_id}-{i}",
                    provider_id=f"h2h-{home_team_id}-{away_team_id}-{i}",
                    home_team_id=home_team_id if is_home else away_team_id,
                    away_team_id=away_team_id if is_home else home_team_id,
                    competition_id=TEAM_BY_ID[home_team_id].competition_id,
                    kickoff_time=datetime.combine(match_date, time(15, 0)),
                    status=FixtureStatus.FINISHED,
                    home_score=hs,
                    away_score=as_,
                )
            )
        return sorted(meetings, key=lambda f: f.kickoff_time, reverse=True)[:limit]

    def get_odds(self, fixture_id: str) -> list[MarketOdd]:
        try:
            index = int(fixture_id.rsplit("-", 1)[1]) - 1
            _competition_id, home_id, away_id = PAIRINGS[index]
        except (ValueError, IndexError):
            return []

        home_attack, home_defence = _team_strength(home_id)
        away_attack, away_defence = _team_strength(away_id)
        home_lambda = 1.50 * (home_attack / 1.35) * (away_defence / 1.05)
        away_lambda = 1.25 * (away_attack / 1.35) * (home_defence / 1.05)
        probabilities = market_probabilities(build_score_matrix(home_lambda, away_lambda))

        # Deterministic odds noise: some fixtures genuinely offer value,
        # others do not. The optimiser must be able to reject the bad ones.
        boosts = {0: 1.16, 1: 1.05, 2: 1.20, 3: 0.97, 4: 1.10, 5: 1.02, 6: 1.18, 7: 0.95}
        boost = boosts.get(index, 1.0)
        captured_at = datetime.combine(date.today(), time(9, 0))
        odds: list[MarketOdd] = []
        for (market, selection), probability in probabilities.items():
            if probability <= 0.001:
                continue
            value = min(20.0, max(1.01, round((1.0 / probability) / 1.06 * boost, 2)))
            odds.append(
                MarketOdd(
                    fixture_id=fixture_id,
                    bookmaker="MockBook",
                    market=market,
                    selection=selection,
                    decimal_odds=value,
                    captured_at=captured_at,
                )
            )
        return odds

    def get_standings(self, competition_id: str) -> list[dict]:
        teams = self.get_teams(competition_id)
        return [
            {
                "position": i + 1,
                "team_id": team.id,
                "team_name": team.name,
                "played": 20,
                "points": 45 - i * 6,
            }
            for i, team in enumerate(teams)
        ]
