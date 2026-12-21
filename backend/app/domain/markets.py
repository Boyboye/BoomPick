"""Derive market probabilities from a Poisson score matrix."""

from collections.abc import Mapping

import numpy as np

from .enums import Market, SelectionName
from .poisson import MAX_GOALS

MarketKey = tuple[Market, SelectionName]


def market_probabilities(matrix: np.ndarray) -> dict[MarketKey, float]:
    """Return probabilities for every supported market/selection pair."""
    n = min(matrix.shape[0], MAX_GOALS + 1)
    matrix = matrix[:n, :n]
    if matrix.shape[0] != matrix.shape[1]:
        raise ValueError("score matrix must be square")

    goals_grid = np.add.outer(np.arange(n), np.arange(n))
    # Rows are home goals, columns are away goals: row > column means home win.
    home_win = np.tril(np.ones_like(matrix, dtype=bool), k=-1)
    away_win = np.triu(np.ones_like(matrix, dtype=bool), k=1)
    draw = np.eye(n, dtype=bool)
    both_score = np.outer(np.arange(n) > 0, np.arange(n) > 0)

    home = float(matrix[home_win].sum())
    drawn = float(matrix[draw].sum())
    away = float(matrix[away_win].sum())
    btts_yes = float(matrix[both_score].sum())
    non_draw = home + away

    result: dict[MarketKey, float] = {
        (Market.MATCH_RESULT, SelectionName.HOME): home,
        (Market.MATCH_RESULT, SelectionName.DRAW): drawn,
        (Market.MATCH_RESULT, SelectionName.AWAY): away,
        (Market.DOUBLE_CHANCE, SelectionName.HOME_OR_DRAW): home + drawn,
        (Market.DOUBLE_CHANCE, SelectionName.DRAW_OR_AWAY): drawn + away,
        (Market.DOUBLE_CHANCE, SelectionName.HOME_OR_AWAY): home + away,
        (Market.DRAW_NO_BET, SelectionName.HOME): home / non_draw if non_draw > 0 else 0.5,
        (Market.DRAW_NO_BET, SelectionName.AWAY): away / non_draw if non_draw > 0 else 0.5,
        (Market.BTTS, SelectionName.YES): btts_yes,
        (Market.BTTS, SelectionName.NO): 1.0 - btts_yes,
    }

    for line in (1.5, 2.5, 3.5):
        over_key = {
            1.5: Market.OVER_1_5,
            2.5: Market.OVER_2_5,
            3.5: Market.OVER_3_5,
        }[line]
        under_key = {
            2.5: Market.UNDER_2_5,
            3.5: Market.UNDER_3_5,
        }.get(line)
        over = float(matrix[goals_grid > line].sum())
        result[(over_key, SelectionName.OVER)] = over
        if under_key is not None:
            result[(under_key, SelectionName.UNDER)] = 1.0 - over

    # Guard against tiny floating point drift at the extremes.
    return {key: float(np.clip(value, 0.0, 1.0)) for key, value in result.items()}


def probability_for(
    probabilities: Mapping[MarketKey, float], market: Market, selection: SelectionName
) -> float | None:
    return probabilities.get((market, selection))
