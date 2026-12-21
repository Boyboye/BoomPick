"""Poisson-based goal model.

The model estimates expected goals from opponent-adjusted home/away form.
It deliberately avoids arbitrary weighted scores: every probability comes from
a score distribution. Dixon-Coles low-score correction is intentionally left
for v1.1 so the baseline stays transparent and testable.
"""

import numpy as np
from scipy.stats import poisson as scipy_poisson

from .models import GoalExpectancy, TeamFormSummary

MAX_GOALS = 12
_EPS = 0.05
_SHRINK = 0.70  # pull extreme strength estimates back toward league average


def build_score_matrix(
    home_lambda: float, away_lambda: float, max_goals: int = MAX_GOALS
) -> np.ndarray:
    """Return a normalised matrix P(home goals=i, away goals=j)."""
    goals = np.arange(max_goals + 1)
    matrix = np.outer(scipy_poisson.pmf(goals, home_lambda), scipy_poisson.pmf(goals, away_lambda))
    total = matrix.sum()
    if total <= 0:  # defensive guard; lambdas are clamped so this should not happen
        matrix = np.ones_like(matrix) / matrix.size
    else:
        matrix = matrix / total
    return matrix


def estimate_goal_expectancy(
    home_form: TeamFormSummary,
    away_form: TeamFormSummary,
    league_home_avg: float = 1.50,
    league_away_avg: float = 1.25,
    home_advantage: float = 1.0,
    model_version: str = "poisson-v1",
) -> GoalExpectancy:
    """Estimate home and away expected goals from form splits.

    Missing split averages (None) must never be treated as 0.0.
    """
    if (
        home_form.home_goals_for_avg is None
        or home_form.home_goals_against_avg is None
        or away_form.away_goals_for_avg is None
        or away_form.away_goals_against_avg is None
    ):
        raise ValueError("Missing home/away split averages; cannot treat missing stats as zero.")

    home_attack = (home_form.home_goals_for_avg + _EPS) / (league_home_avg + _EPS)
    home_defence = (home_form.home_goals_against_avg + _EPS) / (league_away_avg + _EPS)
    away_attack = (away_form.away_goals_for_avg + _EPS) / (league_away_avg + _EPS)
    away_defence = (away_form.away_goals_against_avg + _EPS) / (league_home_avg + _EPS)

    raw_home = league_home_avg * home_attack * away_defence * home_advantage
    raw_away = league_away_avg * away_attack * home_defence

    home_lambda = _SHRINK * raw_home + (1 - _SHRINK) * league_home_avg
    away_lambda = _SHRINK * raw_away + (1 - _SHRINK) * league_away_avg

    return GoalExpectancy(
        home=float(np.clip(home_lambda, 0.20, 5.0)),
        away=float(np.clip(away_lambda, 0.20, 5.0)),
        model_version=model_version,
    )
