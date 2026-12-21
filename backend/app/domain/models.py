"""Pydantic models shared by the API, services and repository layer.

These models are the contract with the frontend. Field names and enum values
must stay in sync with ``frontend/src/lib/types.ts``.
"""

from datetime import date, datetime

from pydantic import BaseModel, Field, computed_field

from .enums import (
    AnalysisStatus,
    FixtureStatus,
    Market,
    Period,
    ResultStatus,
    SelectionName,
    SelectionStatus,
)

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    email: str
    password: str


class SessionStatus(BaseModel):
    authenticated: bool
    email: str | None = None
    role: str | None = None


# ---------------------------------------------------------------------------
# Source data
# ---------------------------------------------------------------------------


class Competition(BaseModel):
    id: str
    provider_id: str
    name: str
    country: str
    season: str


class Team(BaseModel):
    id: str
    provider_id: str
    name: str
    competition_id: str


class Fixture(BaseModel):
    id: str
    provider_id: str
    home_team_id: str
    away_team_id: str
    competition_id: str
    kickoff_time: datetime
    status: FixtureStatus = FixtureStatus.SCHEDULED
    home_score: int | None = None
    away_score: int | None = None


class FixtureView(BaseModel):
    """Fixture with display labels resolved, returned to the UI."""

    id: str
    provider_id: str
    home_team_id: str
    away_team_id: str
    home_team_name: str
    away_team_name: str
    competition_id: str
    competition_name: str
    country: str
    season: str
    kickoff_time: datetime
    status: FixtureStatus
    analysis_status: AnalysisStatus = AnalysisStatus.PENDING
    skip_reason: str | None = None
    home_score: int | None = None
    away_score: int | None = None

    @computed_field
    @property
    def label(self) -> str:
        return f"{self.home_team_name} vs {self.away_team_name}"


class MarketOdd(BaseModel):
    fixture_id: str
    bookmaker: str
    market: Market
    selection: SelectionName
    decimal_odds: float
    captured_at: datetime


class ManualOddsRequest(BaseModel):
    bookmaker: str = Field(default="SportyBet (Manual)", min_length=1, max_length=64)
    market: Market
    selection: SelectionName
    decimal_odds: float = Field(gt=1.0, le=1000.0)


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------


class DataQuality(BaseModel):
    complete: bool
    missing_fields: list[str] = Field(default_factory=list)
    stale: bool = False
    provider: str
    retrieved_at: datetime
    notes: list[str] = Field(default_factory=list)


class TeamFormSummary(BaseModel):
    team_id: str
    matches: int
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_for: int = 0
    goals_against: int = 0
    form_last_five: list[str] = Field(default_factory=list)
    home_goals_for_avg: float | None = None
    home_goals_against_avg: float | None = None
    away_goals_for_avg: float | None = None
    away_goals_against_avg: float | None = None
    clean_sheets: int = 0
    failed_to_score: int = 0


class HeadToHeadSummary(BaseModel):
    matches: int
    home_wins: int = 0
    draws: int = 0
    away_wins: int = 0
    avg_goals: float = 0.0
    over_2_5_frequency: float = 0.0
    btts_frequency: float = 0.0


class GoalExpectancy(BaseModel):
    home: float
    away: float
    model_version: str


class MarketProbabilityView(BaseModel):
    market: Market
    selection: SelectionName
    probability: float
    fair_odds: float | None = None
    bookmaker_odds: float | None = None
    bookmaker: str | None = None
    implied_probability: float | None = None
    expected_value: float | None = None


class MatchAnalysis(BaseModel):
    fixture_id: str
    status: AnalysisStatus = AnalysisStatus.ANALYSED
    data_quality: DataQuality
    home_form: TeamFormSummary
    away_form: TeamFormSummary
    h2h: HeadToHeadSummary | None = None
    goal_expectancy: GoalExpectancy | None = None
    market_probabilities: list[MarketProbabilityView] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    skip_reason: str | None = None


# ---------------------------------------------------------------------------
# Selection + accumulator
# ---------------------------------------------------------------------------


class SelectionCandidate(BaseModel):
    id: str
    fixture_id: str
    fixture_label: str
    competition_name: str
    kickoff_time: datetime
    market: Market
    selection: SelectionName
    bookmaker: str
    odds: float
    implied_probability: float
    estimated_probability: float
    expected_value: float
    confidence: float
    data_completeness: float
    status: SelectionStatus = SelectionStatus.QUALIFIED
    reject_reasons: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    model_version: str


class AccumulatorSelectionView(BaseModel):
    prediction_id: str | None = None
    fixture_id: str
    fixture_label: str
    market: Market
    selection: SelectionName
    odds: float
    estimated_probability: float
    reason: str


class AccumulatorPlan(BaseModel):
    date: date
    target_odds: float
    recommended: bool
    reason: str | None = None
    combined_odds: float = 0.0
    estimated_probability: float = 0.0
    expected_return: float = 0.0
    selection_count: int = 0
    selections: list[AccumulatorSelectionView] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    independence_disclosure: str = (
        "Accumulator probability is an approximation: it multiplies individual "
        "probabilities and assumes independence, which is not guaranteed."
    )
    model_version: str
    saved: bool = False
    accumulator_id: str | None = None


# ---------------------------------------------------------------------------
# Tracking + analytics
# ---------------------------------------------------------------------------


class AccumulatorRecord(BaseModel):
    """Stored accumulator with financial fields for analytics."""

    id: str
    prediction_date: date
    target_odds: float
    combined_odds: float
    estimated_probability: float
    status: ResultStatus = ResultStatus.PENDING
    total_stake: float
    potential_return: float
    profit_loss: float = 0.0
    prediction_ids: list[str] = Field(default_factory=list)
    created_at: datetime


class PredictionRecord(BaseModel):
    id: str
    prediction_date: date
    fixture_id: str
    fixture_label: str
    competition_name: str
    market: Market
    selection: SelectionName
    bookmaker: str
    odds: float
    fair_odds: float | None = None
    estimated_probability: float
    expected_value: float | None = None
    confidence: float
    model_version: str
    predicted_at: datetime
    result_status: ResultStatus = ResultStatus.PENDING
    actual_outcome: bool | None = None
    stake_kobo: int = 100000
    profit_loss_kobo: int | None = None
    settled_at: datetime | None = None
    final_home_score: int | None = None
    final_away_score: int | None = None
    is_sandbox: bool = False


class ResultUpdateRequest(BaseModel):
    result_status: ResultStatus
    actual_outcome: bool | None = None


class MarketBreakdown(BaseModel):
    market: str
    count: int
    wins: int
    roi: float


class LeagueBreakdown(BaseModel):
    competition: str
    count: int
    wins: int
    roi: float


class CalibrationBucket(BaseModel):
    bucket: str
    count: int
    actual_rate: float
    average_estimated: float


class AnalyticsSummary(BaseModel):
    period: Period
    # Individual prediction metrics (primary in v1, strictly separate from accumulators).
    total_predictions: int = 0
    predictions_won: int = 0
    predictions_lost: int = 0
    predictions_void: int = 0
    predictions_pending: int = 0
    prediction_win_rate: float = 0.0
    prediction_total_stakes_kobo: int = 0
    prediction_total_returns_kobo: int = 0
    prediction_net_profit_kobo: int = 0
    prediction_roi: float = 0.0
    min_sample_size: int = 100
    sample_size_met: bool = False

    # Accumulator metrics (kept separate from individual predictions).
    total_accumulators: int = 0
    won: int = 0
    lost: int = 0
    void: int = 0
    pending: int = 0
    win_rate: float = 0.0
    average_combined_odds: float = 0.0
    total_stakes: float = 0.0
    total_returns: float = 0.0
    net_profit: float = 0.0
    roi: float = 0.0
    average_estimated_probability: float = 0.0

    # Calibration & breakdowns across settled individual predictions.
    brier_score: float | None = None
    log_loss: float | None = None
    by_market: list[MarketBreakdown] = Field(default_factory=list)
    by_league: list[LeagueBreakdown] = Field(default_factory=list)
    calibration: list[CalibrationBucket] = Field(default_factory=list)


class AnalysisRunResult(BaseModel):
    date: date
    fixtures_retrieved: int = 0
    fixtures_analysed: int = 0
    fixtures_skipped: int = 0
    qualifying_selections: int = 0
    predictions_logged: int = 0
    predictions_settled: int = 0
    accumulator_recommended: bool = False
    reasons: list[str] = Field(default_factory=list)


class AutomationRunRecord(BaseModel):
    id: str
    job_type: str
    target_date: date
    started_at: datetime
    finished_at: datetime | None = None
    status: str  # running | success | partial | failed
    fixtures_fetched: int = 0
    fixtures_analysed: int = 0
    fixtures_skipped: int = 0
    predictions_logged: int = 0
    predictions_settled: int = 0
    error_summary: str | None = None


class SettlementSummary(BaseModel):
    checked: int = 0
    settled: int = 0
    won: int = 0
    lost: int = 0
    void: int = 0
    still_pending: int = 0
    errors: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    version: str
    provider: str
    model_version: str
    repository: str = "in_memory"
    auth_required: bool = True
