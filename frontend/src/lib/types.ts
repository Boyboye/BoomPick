// Contract with the backend. Keep in sync with backend/app/domain/models.py.

export type FixtureStatus =
  | 'scheduled'
  | 'live'
  | 'finished'
  | 'postponed'
  | 'cancelled';

export type AnalysisStatus = 'pending' | 'analysed' | 'skipped' | 'failed';

export type Market =
  | '1x2'
  | 'double_chance'
  | 'over_1_5'
  | 'over_2_5'
  | 'over_3_5'
  | 'under_2_5'
  | 'under_3_5'
  | 'draw_no_bet'
  | 'btts';

export type SelectionName =
  | 'home'
  | 'draw'
  | 'away'
  | 'home_or_draw'
  | 'draw_or_away'
  | 'home_or_away'
  | 'over'
  | 'under'
  | 'yes'
  | 'no';

export type SelectionStatus = 'qualified' | 'rejected';
export type ResultStatus = 'pending' | 'won' | 'lost' | 'void' | 'postponed' | 'abandoned';
export type Period = 'day' | 'week' | 'month' | 'all';

export interface SessionStatus {
  authenticated: boolean;
  email: string | null;
  role: string | null;
}

export interface FixtureView {
  id: string;
  provider_id: string;
  home_team_id: string;
  away_team_id: string;
  home_team_name: string;
  away_team_name: string;
  competition_id: string;
  competition_name: string;
  country: string;
  season: string;
  kickoff_time: string;
  status: FixtureStatus;
  analysis_status: AnalysisStatus;
  skip_reason: string | null;
  home_score: number | null;
  away_score: number | null;
  label: string;
}

export interface DataQuality {
  complete: boolean;
  missing_fields: string[];
  stale: boolean;
  provider: string;
  retrieved_at: string;
  notes: string[];
}

export interface TeamFormSummary {
  team_id: string;
  matches: number;
  wins: number;
  draws: number;
  losses: number;
  goals_for: number;
  goals_against: number;
  form_last_five: string[];
  home_goals_for_avg: number | null;
  home_goals_against_avg: number | null;
  away_goals_for_avg: number | null;
  away_goals_against_avg: number | null;
  clean_sheets: number;
  failed_to_score: number;
}

export interface HeadToHeadSummary {
  matches: number;
  home_wins: number;
  draws: number;
  away_wins: number;
  avg_goals: number;
  over_2_5_frequency: number;
  btts_frequency: number;
}

export interface GoalExpectancy {
  home: number;
  away: number;
  model_version: string;
}

export interface MarketProbabilityView {
  market: Market;
  selection: SelectionName;
  probability: number;
  fair_odds: number | null;
  bookmaker_odds: number | null;
  bookmaker: string | null;
  implied_probability: number | null;
  expected_value: number | null;
}

export interface MatchAnalysis {
  fixture_id: string;
  status: AnalysisStatus;
  data_quality: DataQuality;
  home_form: TeamFormSummary;
  away_form: TeamFormSummary;
  h2h: HeadToHeadSummary | null;
  goal_expectancy: GoalExpectancy | null;
  market_probabilities: MarketProbabilityView[];
  evidence: string[];
  risks: string[];
  skip_reason: string | null;
}

export interface ManualOddsRequest {
  bookmaker: string;
  market: Market;
  selection: SelectionName;
  decimal_odds: number;
}

export interface SelectionCandidate {
  id: string;
  fixture_id: string;
  fixture_label: string;
  competition_name: string;
  kickoff_time: string;
  market: Market;
  selection: SelectionName;
  bookmaker: string;
  odds: number;
  implied_probability: number;
  estimated_probability: number;
  expected_value: number;
  confidence: number;
  data_completeness: number;
  status: SelectionStatus;
  reject_reasons: string[];
  evidence: string[];
  risks: string[];
  model_version: string;
}

export interface AccumulatorSelectionView {
  prediction_id: string | null;
  fixture_id: string;
  fixture_label: string;
  market: Market;
  selection: SelectionName;
  odds: number;
  estimated_probability: number;
  reason: string;
}

export interface AccumulatorPlan {
  date: string;
  target_odds: number;
  recommended: boolean;
  reason: string | null;
  combined_odds: number;
  estimated_probability: number;
  expected_return: number;
  selection_count: number;
  selections: AccumulatorSelectionView[];
  risk_flags: string[];
  independence_disclosure: string;
  model_version: string;
  saved: boolean;
  accumulator_id: string | null;
}

export interface PredictionRecord {
  id: string;
  prediction_date: string;
  fixture_id: string;
  fixture_label: string;
  competition_name: string;
  market: Market;
  selection: SelectionName;
  bookmaker: string;
  odds: number;
  fair_odds: number | null;
  estimated_probability: number;
  expected_value: number | null;
  confidence: number;
  model_version: string;
  predicted_at: string;
  result_status: ResultStatus;
  actual_outcome: boolean | null;
  stake_kobo: number;
  profit_loss_kobo: number | null;
  settled_at: string | null;
  final_home_score: number | null;
  final_away_score: number | null;
  is_sandbox: boolean;
}

export interface MarketBreakdown {
  market: string;
  count: number;
  wins: number;
  roi: number;
}

export interface LeagueBreakdown {
  competition: string;
  count: number;
  wins: number;
  roi: number;
}

export interface CalibrationBucket {
  bucket: string;
  count: number;
  actual_rate: number;
  average_estimated: number;
}

export interface AnalyticsSummary {
  period: Period;
  total_predictions: number;
  predictions_won: number;
  predictions_lost: number;
  predictions_void: number;
  predictions_pending: number;
  prediction_win_rate: number;
  prediction_total_stakes_kobo: number;
  prediction_total_returns_kobo: number;
  prediction_net_profit_kobo: number;
  prediction_roi: number;
  min_sample_size: number;
  sample_size_met: boolean;

  total_accumulators: number;
  won: number;
  lost: number;
  void: number;
  pending: number;
  win_rate: number;
  average_combined_odds: number;
  total_stakes: number;
  total_returns: number;
  net_profit: number;
  roi: number;
  average_estimated_probability: number;
  brier_score: number | null;
  log_loss: number | null;
  by_market: MarketBreakdown[];
  by_league: LeagueBreakdown[];
  calibration: CalibrationBucket[];
}

export interface AnalysisRunResult {
  date: string;
  fixtures_retrieved: number;
  fixtures_analysed: number;
  fixtures_skipped: number;
  qualifying_selections: number;
  predictions_logged: number;
  predictions_settled: number;
  accumulator_recommended: boolean;
  reasons: string[];
}

export interface AutomationRunRecord {
  id: string;
  job_type: string;
  target_date: string;
  started_at: string;
  finished_at: string | null;
  status: string;
  fixtures_fetched: number;
  fixtures_analysed: number;
  fixtures_skipped: number;
  predictions_logged: number;
  predictions_settled: number;
  error_summary: string | null;
}

export interface SettlementSummary {
  checked: number;
  settled: number;
  won: number;
  lost: number;
  void: number;
  still_pending: number;
  errors: string[];
}

export interface HealthResponse {
  status: string;
  version: string;
  provider: string;
  model_version: string;
  repository: string;
  auth_required: boolean;
}
