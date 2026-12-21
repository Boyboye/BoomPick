"""Selection quality rules and ranking.

Prediction probability, confidence and expected value are kept as three
distinct measurements, as required by the PRD.
"""

from .enums import SelectionStatus
from .models import (
    DataQuality,
    MatchAnalysis,
    SelectionCandidate,
    TeamFormSummary,
)


def implied_probability(odds: float) -> float:
    if odds <= 0:
        raise ValueError("decimal odds must be positive")
    return 1.0 / odds


def expected_value(estimated_probability: float, odds: float) -> float:
    """Return EV per 1 unit staked: p * odds - 1."""
    return estimated_probability * odds - 1.0


def data_completeness(quality: DataQuality) -> float:
    penalty = min(len(quality.missing_fields) * 0.15, 0.75)
    if quality.stale:
        penalty += 0.20
    return round(max(0.0, 1.0 - penalty), 3)


def analysis_confidence(analysis: MatchAnalysis) -> float:
    """Confidence in the quality of the analysis, NOT the win probability."""
    home_matches = analysis.home_form.matches
    away_matches = analysis.away_form.matches
    sample_score = min(min(home_matches, away_matches) / 15.0, 1.0)
    completeness = data_completeness(analysis.data_quality)
    h2h_bonus = 0.05 if analysis.h2h and analysis.h2h.matches >= 3 else 0.0
    return round(min(1.0, 0.60 * sample_score + 0.35 * completeness + h2h_bonus), 3)


def evaluate_candidate(
    candidate: SelectionCandidate,
    min_probability: float,
    min_ev: float,
    min_confidence: float,
) -> SelectionCandidate:
    """Apply the minimum quality gates and annotate rejection reasons."""
    reasons: list[str] = []
    if candidate.odds < 1.01:
        reasons.append("invalid_odds")
    if candidate.estimated_probability < min_probability:
        reasons.append("probability_below_minimum")
    if candidate.expected_value < min_ev:
        reasons.append("expected_value_below_minimum")
    if candidate.confidence < min_confidence:
        reasons.append("confidence_below_minimum")
    if candidate.data_completeness < 0.60:
        reasons.append("insufficient_data")

    candidate.reject_reasons = reasons
    candidate.status = SelectionStatus.QUALIFIED if not reasons else SelectionStatus.REJECTED
    return candidate


def rank_candidates(
    candidates: list[SelectionCandidate], sort_by: str = "ev"
) -> list[SelectionCandidate]:
    """Sort qualified selections first, then by the requested metric."""
    key_map = {
        "probability": lambda c: c.estimated_probability,
        "confidence": lambda c: c.confidence,
        "ev": lambda c: c.expected_value,
    }
    key = key_map.get(sort_by, key_map["ev"])
    return sorted(
        candidates,
        key=lambda c: (c.status == SelectionStatus.QUALIFIED, key(c)),
        reverse=True,
    )


def form_letter(result: str, team_id: str, home_id: str, away_id: str) -> str:
    """Convert a finished fixture into W/D/L from one team's perspective."""
    if result == "postponed":
        return "P"
    if team_id == home_id:
        return {"W": "W", "D": "D", "L": "L"}.get(result, "?")
    if team_id == away_id:
        return {"W": "L", "D": "D", "L": "W"}.get(result, "?")
    return "?"


def summarise_form(team: TeamFormSummary) -> str:
    return "".join(team.form_last_five) or "—"
