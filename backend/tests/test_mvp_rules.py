from datetime import UTC, date, datetime, timedelta

import numpy as np
import pytest

from app.config import Settings
from app.domain.enums import (
    AnalysisStatus,
    FixtureStatus,
    Market,
    Period,
    ResultStatus,
    SelectionName,
)
from app.domain.markets import market_probabilities
from app.domain.models import (
    Competition,
    Fixture,
    MarketOdd,
    PredictionRecord,
    Team,
    TeamFormSummary,
)
from app.domain.poisson import build_score_matrix, estimate_goal_expectancy
from app.providers.base import FootballProvider
from app.repositories.sqlite_repo import SQLiteRepository
from app.services.pipeline import BoomPickService, _evaluate_market_outcome


class _SparseProvider(FootballProvider):
    name = "sparse"

    def __init__(self, kickoff_time: datetime, history_count: int = 3) -> None:
        self._kickoff = kickoff_time
        self._history_count = history_count

    def get_competitions(self) -> list[Competition]:
        return [Competition(id="c1", provider_id="1", name="Premier League", country="England", season="2026")]

    def get_teams(self, competition_id: str) -> list[Team]:
        return [
            Team(id="t1", provider_id="1", name="Alpha FC", competition_id="c1"),
            Team(id="t2", provider_id="2", name="Beta FC", competition_id="c1"),
        ]

    def get_fixtures(self, on_date: date) -> list[Fixture]:
        return [
            Fixture(
                id="fx-1",
                provider_id="fx-1",
                home_team_id="t1",
                away_team_id="t2",
                competition_id="c1",
                kickoff_time=self._kickoff,
                status=FixtureStatus.SCHEDULED,
            )
        ]

    def get_finished_fixtures(self, team_id: str, before: date, limit: int) -> list[Fixture]:
        return [
            Fixture(
                id=f"h-{team_id}-{i}",
                provider_id=f"h-{team_id}-{i}",
                home_team_id="t1",
                away_team_id="t2",
                competition_id="c1",
                kickoff_time=datetime(2026, 10, 1, 15, 0) + timedelta(days=i),
                status=FixtureStatus.FINISHED,
                home_score=2,
                away_score=1,
            )
            for i in range(self._history_count)
        ]

    def get_head_to_head(self, home_team_id: str, away_team_id: str, limit: int) -> list[Fixture]:
        return []

    def get_odds(self, fixture_id: str) -> list[MarketOdd]:
        return [
            MarketOdd(
                fixture_id=fixture_id,
                bookmaker="TestBook",
                market=Market.MATCH_RESULT,
                selection=SelectionName.HOME,
                decimal_odds=2.5,
                captured_at=datetime.now(UTC).replace(tzinfo=None),
            )
        ]


def test_draw_no_bet_probabilities_and_settlement():
    probs = market_probabilities(build_score_matrix(1.6, 1.1))
    dnb_home = probs[(Market.DRAW_NO_BET, SelectionName.HOME)]
    dnb_away = probs[(Market.DRAW_NO_BET, SelectionName.AWAY)]
    assert np.isclose(dnb_home + dnb_away, 1.0)
    assert dnb_home > dnb_away

    assert _evaluate_market_outcome(Market.DRAW_NO_BET, SelectionName.HOME, 1, 1) == "void"
    assert _evaluate_market_outcome(Market.DRAW_NO_BET, SelectionName.HOME, 2, 1) == "won"
    assert _evaluate_market_outcome(Market.DRAW_NO_BET, SelectionName.HOME, 0, 1) == "lost"


def test_missing_stats_never_treated_as_zero(tmp_path):
    form_missing = TeamFormSummary(team_id="t1", matches=0)
    assert form_missing.home_goals_for_avg is None
    with pytest.raises(ValueError):
        estimate_goal_expectancy(form_missing, form_missing)

    repo = SQLiteRepository(str(tmp_path / "sparse.db"))
    future_kickoff = datetime.now(UTC).replace(tzinfo=None) + timedelta(days=1)
    service = BoomPickService(Settings(), _SparseProvider(future_kickoff, history_count=3), repo)

    summary, _ = service.run_analysis(future_kickoff.date())
    assert summary["fixtures_skipped"] == 1
    assert summary["fixtures_analysed"] == 0
    analysis = service.get_analysis("fx-1")
    assert analysis is not None
    assert analysis.status == AnalysisStatus.SKIPPED
    assert analysis.goal_expectancy is None
    assert analysis.away_form.home_goals_for_avg is None
    assert analysis.home_form.away_goals_for_avg is None


def test_no_predictions_logged_after_kickoff(tmp_path):
    repo = SQLiteRepository(str(tmp_path / "kickoff.db"))
    past_kickoff = datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=2)
    service = BoomPickService(Settings(), _SparseProvider(past_kickoff, history_count=12), repo)

    summary, _ = service.run_analysis(past_kickoff.date())
    assert summary["fixtures_analysed"] == 1
    assert summary["predictions_logged"] == 0
    assert service.predictions() == []


def test_sqlite_immutability_duplicates_and_settlement(tmp_path):
    db_file = tmp_path / "boompick_test.db"
    repo = SQLiteRepository(str(db_file))
    tomorrow = date.today() + timedelta(days=1)
    kickoff = datetime.combine(tomorrow, datetime.min.time()) + timedelta(hours=18)

    comp = Competition(id="c1", provider_id="1", name="Premier League", country="England", season="2026")
    t1 = Team(id="t1", provider_id="1", name="Arsenal", competition_id="c1")
    t2 = Team(id="t2", provider_id="2", name="Chelsea", competition_id="c1")
    repo.ensure_reference_data([comp], [t1, t2])

    fixture = Fixture(
        id="fx-100",
        provider_id="100",
        home_team_id="t1",
        away_team_id="t2",
        competition_id="c1",
        kickoff_time=kickoff,
    )
    # Upserting twice must not create duplicates.
    repo.upsert_fixtures([fixture])
    repo.upsert_fixtures([fixture])
    assert len(repo.list_fixtures(tomorrow)) == 1

    pred_live = PredictionRecord(
        id="fx-100:draw_no_bet:home",
        prediction_date=tomorrow,
        fixture_id="fx-100",
        fixture_label="Arsenal vs Chelsea",
        competition_name="Premier League",
        market=Market.DRAW_NO_BET,
        selection=SelectionName.HOME,
        bookmaker="SportyBet (Manual)",
        odds=2.0,
        fair_odds=1.8,
        estimated_probability=0.55,
        expected_value=0.10,
        confidence=0.85,
        model_version="poisson-v1",
        predicted_at=datetime.now(UTC).replace(tzinfo=None),
        stake_kobo=100000,
        is_sandbox=False,
    )
    pred_sandbox = pred_live.model_copy(
        update={"id": "fx-100:1x2:away", "selection": SelectionName.AWAY, "is_sandbox": True}
    )

    assert repo.save_predictions([pred_live, pred_sandbox]) == 2
    # Attempted overwrite of existing prediction must be ignored.
    tampered = pred_live.model_copy(update={"odds": 9.99, "model_version": "hacked"})
    assert repo.save_predictions([tampered]) == 0
    stored = repo.get_prediction(pred_live.id)
    assert stored is not None
    assert stored.odds == 2.0
    assert stored.model_version == "poisson-v1"

    # Clearing sandbox removes only sandbox row; live record stays intact.
    assert repo.clear_sandbox_predictions() == 1
    assert len(repo.list_predictions()) == 1

    # Automated settlement on finished draw makes DNB void (0 kobo P/L).
    repo.update_fixture_result("fx-100", FixtureStatus.FINISHED, 1, 1)
    service = BoomPickService(Settings(), _SparseProvider(kickoff), repo)
    settlement = service.settle_pending_predictions(log_run=True)
    assert settlement.settled == 1
    assert settlement.void == 1

    settled = repo.get_prediction(pred_live.id)
    assert settled is not None
    assert settled.result_status == ResultStatus.VOID
    assert settled.profit_loss_kobo == 0
    assert settled.odds == 2.0

    # Add a settled loss and verify analytics tracks individual predictions separately.
    loss_pred = pred_live.model_copy(
        update={"id": "fx-100:over_2_5:over", "market": Market.OVER_2_5, "selection": SelectionName.OVER}
    )
    repo.save_predictions([loss_pred])
    service.settle_pending_predictions()
    summary = service.analytics(Period.ALL)
    assert summary.total_predictions == 2
    assert summary.predictions_lost == 1
    assert summary.predictions_void == 1
    assert summary.prediction_net_profit_kobo == -100000
    assert summary.total_accumulators == 0
