"""Accumulator optimiser.

Searches combinations of qualified selections, enforces no same-match legs,
and flags correlation risk. It never forces an accumulator to hit the target.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import date
from itertools import combinations

from .enums import SelectionStatus
from .models import AccumulatorPlan, AccumulatorSelectionView, SelectionCandidate


@dataclass(frozen=True)
class OptimiserConfig:
    target_odds: float = 5.0
    tolerance: float = 0.5
    min_expected_value: float = 0.02
    max_legs: int = 5
    pool_cap: int = 24


def combined_odds(odds: list[float]) -> float:
    result = 1.0
    for value in odds:
        result *= value
    return result


def _reason_for_no_candidates(candidates: list[SelectionCandidate]) -> str:
    if not candidates:
        return "insufficient_suitable_fixtures: no qualifying selections were produced"
    counts = Counter(reason for c in candidates for reason in c.reject_reasons)
    if counts.get("expected_value_below_minimum", 0) >= counts.get("confidence_below_minimum", 0):
        return "poor_estimated_value: available odds do not compensate for estimated probabilities"
    return (
        "inadequate_probability_confidence: underlying analyses did not meet quality requirements"
    )


def build_accumulator(
    prediction_date: date,
    candidates: list[SelectionCandidate],
    config: OptimiserConfig,
    model_version: str,
) -> AccumulatorPlan:
    """Return the strongest defensible combination, or an explicit no-bet plan."""
    qualified = [c for c in candidates if c.status == SelectionStatus.QUALIFIED]
    if not qualified:
        return AccumulatorPlan(
            date=prediction_date,
            target_odds=config.target_odds,
            recommended=False,
            reason=_reason_for_no_candidates(candidates),
            model_version=model_version,
        )

    # Keep the search bounded. Prefer high-EV candidates, but retain variety
    # across fixtures so a combination can actually reach the target odds.
    ranked = sorted(qualified, key=lambda c: c.expected_value, reverse=True)[: config.pool_cap]

    lower = config.target_odds - config.tolerance
    upper = config.target_odds + config.tolerance
    best: tuple[float, tuple[SelectionCandidate, ...]] | None = None

    for size in range(2, min(config.max_legs, len(ranked)) + 1):
        for combo in combinations(ranked, size):
            fixture_ids = {c.fixture_id for c in combo}
            if len(fixture_ids) != len(combo):
                continue  # never two legs from the same match in v1

            odds = combined_odds([c.odds for c in combo])
            if not (lower <= odds <= upper):
                continue

            probability = 1.0
            for candidate in combo:
                probability *= candidate.estimated_probability
            ev = probability * odds - 1.0
            if ev < config.min_expected_value:
                continue

            distance_penalty = abs(odds - config.target_odds) / config.target_odds
            leg_penalty = 0.015 * max(0, size - 3)
            competition_penalty = 0.02 * (len(combo) - len({c.competition_name for c in combo}))
            market_penalty = 0.01 * (len(combo) - len({c.market for c in combo}))
            score = (
                ev - 0.10 * distance_penalty - leg_penalty - competition_penalty - market_penalty
            )

            if best is None or score > best[0]:
                best = (score, combo)

    if best is None:
        return AccumulatorPlan(
            date=prediction_date,
            target_odds=config.target_odds,
            recommended=False,
            reason=(
                "no_combination_reached_target_odds: no set of independent selections "
                f"within {lower:.2f}-{upper:.2f} met the value and quality requirements"
            ),
            model_version=model_version,
        )

    _, combo = best
    odds = combined_odds([c.odds for c in combo])
    probability = 1.0
    for c in combo:
        probability *= c.estimated_probability

    risk_flags: list[str] = []
    competitions = Counter(c.competition_name for c in combo)
    if any(count > 1 for count in competitions.values()):
        risk_flags.append("multiple_legs_from_one_competition")
    markets = Counter(c.market for c in combo)
    if any(count > 1 for count in markets.values()):
        risk_flags.append("repeated_market_type")
    if len({c.kickoff_time.hour for c in combo}) == 1:
        risk_flags.append("simultaneous_kickoffs_share_match_conditions")

    selections = [
        AccumulatorSelectionView(
            fixture_id=c.fixture_id,
            fixture_label=c.fixture_label,
            market=c.market,
            selection=c.selection,
            odds=c.odds,
            estimated_probability=c.estimated_probability,
            reason=(
                f"Estimated probability {c.estimated_probability:.1%} against odds "
                f"{c.odds:.2f} (EV {c.expected_value:+.1%}); confidence {c.confidence:.0%}."
            ),
        )
        for c in combo
    ]

    return AccumulatorPlan(
        date=prediction_date,
        target_odds=config.target_odds,
        recommended=True,
        combined_odds=round(odds, 4),
        estimated_probability=round(probability, 6),
        expected_return=round(probability * odds - 1.0, 6),
        selection_count=len(combo),
        selections=selections,
        risk_flags=risk_flags,
        model_version=model_version,
    )
