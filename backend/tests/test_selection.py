from datetime import datetime

import pytest

from app.domain.enums import Market, SelectionName, SelectionStatus
from app.domain.models import DataQuality, SelectionCandidate
from app.domain.selection import (
    data_completeness,
    evaluate_candidate,
    expected_value,
    implied_probability,
    rank_candidates,
)


def _candidate(ev: float = 0.1) -> SelectionCandidate:
    return SelectionCandidate(
        id="f1:over_2_5:over",
        fixture_id="f1",
        fixture_label="Home vs Away",
        competition_name="Test League",
        kickoff_time=datetime(2026, 12, 15, 20, 0),
        market=Market.OVER_2_5,
        selection=SelectionName.OVER,
        bookmaker="TestBook",
        odds=2.0,
        implied_probability=0.5,
        estimated_probability=0.55,
        expected_value=ev,
        confidence=0.9,
        data_completeness=1.0,
        model_version="poisson-v1",
    )


def test_implied_probability_and_ev():
    assert implied_probability(2.0) == 0.5
    assert expected_value(0.55, 2.0) == pytest.approx(0.1)
    assert expected_value(0.4, 2.0) == pytest.approx(-0.2)


def test_quality_gates_reject_poor_value():
    candidate = evaluate_candidate(_candidate(ev=-0.05), 0.45, 0.02, 0.6)
    assert candidate.status == SelectionStatus.REJECTED
    assert "expected_value_below_minimum" in candidate.reject_reasons


def test_confidence_is_not_a_probability():
    candidate = _candidate()
    assert candidate.confidence == 0.9
    assert candidate.estimated_probability == 0.55
    assert candidate.confidence != candidate.estimated_probability


def test_ranking_puts_qualified_first():
    good = _candidate(0.12)
    bad = evaluate_candidate(_candidate(-0.02), 0.45, 0.02, 0.6)
    ranked = rank_candidates([bad, good], "ev")
    assert ranked[0].id == good.id


def test_data_completeness_distinguishes_missing_from_zero():
    quality = DataQuality(
        complete=False,
        missing_fields=["xg"],
        provider="mock",
        retrieved_at=datetime(2026, 12, 15, 9, 0),
    )
    assert data_completeness(quality) < 1.0
