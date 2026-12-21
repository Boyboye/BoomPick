# API Reference

Base URL (local): `http://localhost:8000`

All application routes are under `/api/`. Responses are JSON. Field names/enum values are defined by the backend contract in `backend/app/domain/models.py` and mirrored in `frontend/src/lib/types.ts`.

## Conventions

- Dates are `YYYY-MM-DD` unless noted.
- Timestamps are ISO 8601 datetimes.
- Enums are lowercase strings (e.g. `scheduled`, `over_2_5`, `pending`).
- Probabilities are decimals in `0..1` (model estimates, not guarantees). Odds are decimal odds.
- Rate metrics (`win_rate`, `roi`) are percentages (`0..100`); calibration rates remain decimals.

### Error format

FastAPI-style errors are returned as JSON, for example:

```json
{
  "detail": "Fixture not found"
}
```

Validation errors use FastAPI's validation shape (`detail` list with location/type/message).

## Endpoints

### GET `/api/health`

Health/config snapshot.

**Response** `200` (`HealthResponse`):

```json
{
  "status": "ok",
  "version": "0.1.0",
  "provider": "mock",
  "model_version": "poisson-v1"
}
```

### GET `/api/fixtures?date=YYYY-MM-DD`

Returns fixtures for a date as `FixtureView[]`.

**Query params**
- `date` (optional, defaults to today): fixture date.

**Response** `200`:

```json
[
  {
    "id": "fix_123",
    "provider_id": "12345",
    "home_team_id": "team_ars",
    "away_team_id": "team_che",
    "home_team_name": "Arsenal",
    "away_team_name": "Chelsea",
    "competition_id": "comp_epl",
    "competition_name": "Premier League",
    "country": "England",
    "season": "2025/2026",
    "kickoff_time": "2026-12-15T17:30:00Z",
    "status": "scheduled",
    "analysis_status": "pending",
    "home_score": null,
    "away_score": null,
    "label": "Arsenal vs Chelsea"
  }
]
```

### POST `/api/analysis/run?date=YYYY-MM-DD`

Runs analysis for fixtures on a date. Retrieves data, computes analysis/probabilities/selections, and returns a run summary.

**Query params**
- `date` (optional, defaults to today): analysis date.

**Response** `200` (`AnalysisRunResult`):

```json
{
  "date": "2026-12-15",
  "fixtures_retrieved": 8,
  "fixtures_analysed": 7,
  "fixtures_skipped": 1,
  "qualifying_selections": 5,
  "accumulator_recommended": true,
  "reasons": []
}
```

When no accumulator is recommended, `accumulator_recommended` is `false` and `reasons` explains why (e.g. insufficient qualifying legs, combined odds outside tolerance).

### GET `/api/analysis/{fixture_id}`

Returns detailed analysis for one fixture.

**Path params**
- `fixture_id` (required).

**Response** `200` (`MatchAnalysis`):

```json
{
  "fixture_id": "fix_123",
  "status": "analysed",
  "data_quality": {
    "complete": true,
    "missing_fields": [],
    "stale": false,
    "provider": "mock",
    "retrieved_at": "2026-12-15T06:00:00Z",
    "notes": []
  },
  "home_form": {
    "team_id": "team_ars",
    "matches": 5,
    "wins": 4,
    "draws": 1,
    "losses": 0,
    "goals_for": 11,
    "goals_against": 3,
    "form_last_five": ["W", "W", "D", "W", "W"],
    "home_goals_for_avg": 2.1,
    "home_goals_against_avg": 0.7,
    "away_goals_for_avg": 1.4,
    "away_goals_against_avg": 1.0,
    "clean_sheets": 2,
    "failed_to_score": 0
  },
  "away_form": {
    "team_id": "team_che",
    "matches": 5,
    "wins": 2,
    "draws": 1,
    "losses": 2,
    "goals_for": 7,
    "goals_against": 6,
    "form_last_five": ["L", "W", "D", "W", "L"],
    "home_goals_for_avg": 1.6,
    "home_goals_against_avg": 1.1,
    "away_goals_for_avg": 1.1,
    "away_goals_against_avg": 1.4,
    "clean_sheets": 1,
    "failed_to_score": 1
  },
  "h2h": {
    "matches": 5,
    "home_wins": 2,
    "draws": 2,
    "away_wins": 1,
    "avg_goals": 2.6,
    "over_2_5_frequency": 0.4,
    "btts_frequency": 0.6
  },
  "goal_expectancy": {
    "home": 1.72,
    "away": 0.98,
    "model_version": "poisson-v1"
  },
  "evidence": [
    "Home side averages 2.10 goals scored at home.",
    "Away side failed to score in 1 of last 5."
  ],
  "risks": [
    "Small sample for H2H.",
    "Model assumes goal independence (Poisson approximation)."
  ],
  "skip_reason": null
}
```

### GET `/api/selections?date=YYYY-MM-DD&sort=...`

Returns ranked selection candidates for a date (`SelectionCandidate[]`).

**Query params**
- `date` (optional, defaults to today): prediction date.
- `sort` (optional, default `ev`): `ev` | `probability` | `confidence`. Qualified selections are always listed before rejected ones.

**Response** `200`:

```json
[
  {
    "id": "pred_001",
    "fixture_id": "fix_123",
    "fixture_label": "Arsenal vs Chelsea",
    "competition_name": "Premier League",
    "kickoff_time": "2026-12-15T17:30:00Z",
    "market": "over_1_5",
    "selection": "over",
    "bookmaker": "MockBook",
    "odds": 1.42,
    "implied_probability": 0.7042,
    "estimated_probability": 0.79,
    "expected_value": 0.1218,
    "confidence": 0.74,
    "data_completeness": 1.0,
    "status": "qualified",
    "reject_reasons": [],
    "evidence": ["Combined goal expectancy supports over 1.5."],
    "risks": ["Late lineup changes can affect totals."],
    "model_version": "poisson-v1"
  }
]
```

### GET `/api/accumulator?date=YYYY-MM-DD&target=5.0`

Returns the accumulator plan for a date. May be recommended or a no-selection response.

**Query params**
- `date` (optional, defaults to today).
- `target` (optional, default from config): target decimal odds. Accepted band is `target ± ODDS_TOLERANCE` (default ±0.50).

**Response** `200` (recommended, `AccumulatorPlan`):

```json
{
  "date": "2026-12-15",
  "target_odds": 5.0,
  "recommended": true,
  "reason": null,
  "combined_odds": 5.08,
  "estimated_probability": 0.22,
  "expected_return": 1.12,
  "selection_count": 4,
  "selections": [
    {
      "prediction_id": "pred_001",
      "fixture_id": "fix_123",
      "fixture_label": "Arsenal vs Chelsea",
      "market": "over_1_5",
      "selection": "over",
      "odds": 1.42,
      "estimated_probability": 0.79,
      "reason": "High estimated probability with positive EV and complete data."
    }
  ],
  "risk_flags": [
    "multiple_legs_from_one_competition",
    "simultaneous_kickoffs_share_match_conditions"
  ],
  "independence_disclosure": "Accumulator probability is an approximation: it multiplies individual probabilities and assumes independence, which is not guaranteed.",
  "model_version": "poisson-v1",
  "saved": false,
  "accumulator_id": null
}
```

**Response** `200` (no recommended accumulator):

```json
{
  "date": "2026-12-15",
  "target_odds": 5.0,
  "recommended": false,
  "reason": "Only 2 qualifying selections available; cannot reach target odds within tolerance without adding low-quality legs.",
  "combined_odds": 0.0,
  "estimated_probability": 0.0,
  "expected_return": 0.0,
  "selection_count": 0,
  "selections": [],
  "risk_flags": [],
  "independence_disclosure": "Accumulator probability is an approximation: it multiplies individual probabilities and assumes independence, which is not guaranteed.",
  "model_version": "poisson-v1",
  "saved": false,
  "accumulator_id": null
}
```

### POST `/api/accumulator/generate?date=YYYY-MM-DD&target=5.0&stake=10`

Generates (and optionally persists) an accumulator plan for a date.

**Query params**
- `date` (required).
- `target` (optional): target odds.
- `stake` (optional): stake amount used for expected return/profit calculations.

**Response** `200`: `AccumulatorPlan` (same shape as above; `saved`/`accumulator_id` may be set when persisted).

### GET `/api/predictions?filters...`

Returns stored prediction records (`PredictionRecord[]`).

**Query params (filters)**
- `date` (optional): prediction date, `YYYY-MM-DD`.
- `result` (optional): `pending` | `won` | `lost` | `void` | `postponed` | `abandoned`.
- `market` (optional): market enum value.
- `model_version` (optional): exact model version string.

**Response** `200`:

```json
[
  {
    "id": "pred_001",
    "prediction_date": "2026-12-15",
    "fixture_id": "fix_123",
    "fixture_label": "Arsenal vs Chelsea",
    "competition_name": "Premier League",
    "market": "over_1_5",
    "selection": "over",
    "bookmaker": "MockBook",
    "odds": 1.42,
    "estimated_probability": 0.79,
    "confidence": 0.74,
    "model_version": "poisson-v1",
    "predicted_at": "2026-12-15T06:05:00Z",
    "result_status": "pending",
    "actual_outcome": null
  }
]
```

### PATCH `/api/predictions/{id}/result`

Manually updates a prediction's result (human verification).

**Path params**
- `id` (required): prediction id.

**Request body** (`ResultUpdateRequest`):

```json
{
  "result_status": "won",
  "actual_outcome": true
}
```

`result_status` is one of `pending|won|lost|void|postponed|abandoned`. `actual_outcome` may be `null` for void/postponed/abandoned cases.

**Response** `200`: updated `PredictionRecord` (same shape as prediction record).

### GET `/api/analytics?period=week`

Returns aggregated performance metrics (`AnalyticsSummary`).

**Query params**
- `period` (optional, default `month`): `day` | `week` | `month` | `all`.

**Response** `200`:

```json
{
  "period": "week",
  "total_accumulators": 10,
  "won": 3,
  "lost": 6,
  "void": 1,
  "pending": 0,
  "win_rate": 33.33,
  "average_combined_odds": 4.96,
  "total_stakes": 100.0,
  "total_returns": 152.4,
  "net_profit": 52.4,
  "roi": 52.4,
  "average_estimated_probability": 0.21,
  "brier_score": null,
  "log_loss": null,
  "by_market": [
    { "market": "over_1_5", "count": 14, "wins": 10, "roi": 18.0 }
  ],
  "by_league": [
    { "competition": "Premier League", "count": 6, "wins": 4, "roi": 22.0 }
  ],
  "calibration": [
    {
      "bucket": "60-80%",
      "count": 12,
      "actual_rate": 0.75,
      "average_estimated": 0.74
    }
  ]
}
```

## Notes

- The accumulator endpoint intentionally supports a **no recommendation** state; clients must handle `recommended=false`.
- `estimated_probability` is a model output; `confidence`/`data_completeness` describe data/model confidence signals. Do not treat them as identical.
- `risk_flags` and `independence_disclosure` should be surfaced in the UI.
- Prediction/odds records are intended as immutable snapshots; result updates change outcome/status fields, not the original odds/probability snapshot.
