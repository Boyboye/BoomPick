import numpy as np

from app.domain.enums import Market, SelectionName
from app.domain.markets import market_probabilities
from app.domain.models import TeamFormSummary
from app.domain.poisson import build_score_matrix, estimate_goal_expectancy


def test_score_matrix_is_normalised():
    matrix = build_score_matrix(1.8, 1.2)
    assert matrix.shape == (13, 13)
    assert np.isclose(matrix.sum(), 1.0)
    assert np.all(matrix >= 0)


def test_stronger_home_team_wins_more_often():
    matrix = build_score_matrix(2.5, 0.7)
    probabilities = market_probabilities(matrix)
    home = probabilities[(Market.MATCH_RESULT, SelectionName.HOME)]
    away = probabilities[(Market.MATCH_RESULT, SelectionName.AWAY)]
    assert home > away


def test_market_probabilities_are_coherent():
    probabilities = market_probabilities(build_score_matrix(1.6, 1.3))
    one_x_two = sum(
        probabilities[(Market.MATCH_RESULT, selection)]
        for selection in (SelectionName.HOME, SelectionName.DRAW, SelectionName.AWAY)
    )
    assert np.isclose(one_x_two, 1.0)
    over = probabilities[(Market.OVER_2_5, SelectionName.OVER)]
    under = probabilities[(Market.UNDER_2_5, SelectionName.UNDER)]
    assert np.isclose(over + under, 1.0)
    assert all(0.0 <= value <= 1.0 for value in probabilities.values())


def test_expectancy_uses_home_and_away_splits():
    strong_home = TeamFormSummary(
        team_id="home",
        matches=20,
        home_goals_for_avg=2.4,
        home_goals_against_avg=0.9,
        away_goals_for_avg=1.0,
        away_goals_against_avg=1.4,
    )
    weak_away = TeamFormSummary(
        team_id="away",
        matches=20,
        home_goals_for_avg=1.2,
        home_goals_against_avg=1.3,
        away_goals_for_avg=0.8,
        away_goals_against_avg=2.2,
    )
    expectancy = estimate_goal_expectancy(strong_home, weak_away)
    assert expectancy.home > expectancy.away
    assert 0.2 <= expectancy.home <= 5.0
    assert expectancy.model_version == "poisson-v1"
