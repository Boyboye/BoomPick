from datetime import date, datetime

from app.domain.accumulator import OptimiserConfig, build_accumulator, combined_odds
from app.domain.enums import Market, SelectionName, SelectionStatus
from app.domain.models import SelectionCandidate


def _candidate(
    fixture_id: str, odds: float, probability: float = 0.72, market=Market.OVER_2_5
) -> SelectionCandidate:
    return SelectionCandidate(
        id=f"{fixture_id}:{market.value}:over",
        fixture_id=fixture_id,
        fixture_label=f"Team {fixture_id} vs Opponent",
        competition_name="Test League",
        kickoff_time=datetime(2026, 12, 15, 20, 0),
        market=market,
        selection=SelectionName.OVER,
        bookmaker="TestBook",
        odds=odds,
        implied_probability=1 / odds,
        estimated_probability=probability,
        expected_value=probability * odds - 1,
        confidence=0.9,
        data_completeness=1.0,
        status=SelectionStatus.QUALIFIED,
        model_version="poisson-v1",
    )


def test_combined_odds_multiplies():
    assert abs(combined_odds([1.3, 1.4, 1.35, 2.0]) - 4.914) < 1e-9


def test_no_qualified_selections_returns_explicit_reason():
    plan = build_accumulator(date(2026, 12, 15), [], OptimiserConfig(), "poisson-v1")
    assert plan.recommended is False
    assert "insufficient_suitable_fixtures" in plan.reason


def test_builds_combination_near_target():
    candidates = [
        _candidate("f1", 1.60),
        _candidate("f2", 1.70),
        _candidate("f3", 1.90),
    ]
    plan = build_accumulator(date(2026, 12, 15), candidates, OptimiserConfig(), "poisson-v1")
    assert plan.recommended is True
    assert 4.5 <= plan.combined_odds <= 5.5
    assert plan.selection_count == 3
    assert 0 < plan.estimated_probability < 1


def test_rejects_two_legs_from_same_fixture():
    candidates = [
        _candidate("f1", 2.2, market=Market.OVER_2_5),
        _candidate("f1", 2.2, market=Market.BTTS),
    ]
    plan = build_accumulator(date(2026, 12, 15), candidates, OptimiserConfig(), "poisson-v1")
    assert plan.recommended is False
    assert plan.reason is not None
