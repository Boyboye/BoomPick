# Architecture

## Overview

BoomPick is a split frontend/backend monorepo:

- **Frontend** (`frontend/`): Next.js 16 + TypeScript + Tailwind v4. Renders fixtures, analysis, selections, accumulator, prediction history, and analytics.
- **Backend** (`backend/`): FastAPI (Python) with `pydantic` models as the API contract. Owns provider adapters, analysis, selection ranking, accumulator optimisation, and persistence.
- **Database** (`supabase/`): Postgres (Supabase) schema for fixtures, stats, odds snapshots, predictions, accumulators, and analysis records.
- **Automation** (`.github/workflows/`): CI checks and a scheduled daily analysis trigger.

## PRD module map

| PRD module | Responsibility | Backend area (scaffold/target) |
|---|---|---|
| 1. Fixture collection | Retrieve daily fixtures from provider | `app/providers/`, `app/api/` fixtures route |
| 2. Football data collection | Historical results, team stats, H2H, odds snapshots | `app/providers/`, `app/repositories/` |
| 3. Match analysis & screening | Form/H2H/goal summaries, data quality, skip reasons | `app/services/analysis*` |
| 4. Prediction & probability engine | Poisson goal expectancy + market probabilities, EV/confidence | `app/services/probability*`, `app/domain/models.py` |
| 5. Accumulator optimisation engine | Filter qualifying selections, combine toward ~5.00 target, no-force rule | `app/services/accumulator*` |
| 6. Prediction tracking | Store immutable prediction snapshots, manual result updates | `app/repositories/`, `app/api/` predictions routes |
| 7. Performance analytics | Win rate, ROI, calibration/profitability summaries | `app/services/analytics*`, `app/api/` analytics route |

## Data flow

```mermaid
flowchart LR
    P[Football provider\nmock / api-football] --> I[Ingestion / provider adapter]
    I --> R[(Repository / Supabase Postgres)]
    R --> A[Analysis service\nform, H2H, goal expectancy]
    A --> PR[Probability engine\nPoisson market probabilities]
    O[Odds snapshot] --> S[Selection engine\nimplied prob, EV, confidence gates]
    PR --> S
    R --> O
    S --> Q[Qualified selections]
    Q --> AC[Accumulator optimiser\ntarget ~5.00, max legs]
    AC -->|recommended| AP[Accumulator plan + saved snapshot]
    AC -->|not safe| NR[No recommended accumulator]
    AP --> T[Tracking\npredictions / accumulator selections]
    T --> AN[Analytics\nROI, win rate, calibration]
    AN --> UI[Next.js dashboard]
    Q --> UI
    NR --> UI
```

## End-to-end flow (daily run)

1. **Provider fetch**: retrieve fixtures for a date (and stats/odds as available). `FOOTBALL_PROVIDER=mock` returns local deterministic data; `api-football` uses the real adapter.
2. **Normalise/store**: map provider payloads into domain models (`Fixture`, `Team`, `Competition`, `MarketOdd`, stats rows).
3. **Analyse fixture**: compute `TeamFormSummary`, `HeadToHeadSummary`, `DataQuality`, and `GoalExpectancy` (Poisson `model_version=poisson-v1` by default).
4. **Estimate markets**: convert goal expectancy into market probabilities (1X2, goals, BTTS, double chance as configured). Record evidence and risks.
5. **Rank selections**: compute implied probability from odds, expected value, confidence/data completeness; reject selections that fail quality gates (`MIN_SELECTION_PROBABILITY`, `MIN_EXPECTED_VALUE`, `MIN_CONFIDENCE`).
6. **Build accumulator**: select a small set of qualified legs (max `MAX_ACCUMULATOR_LEGS`) whose combined odds are near `TARGET_ODDS` within `ODDS_TOLERANCE`.
7. **Return/no-select**: if no combination is sensible, return `recommended=false` with a reason. Never force a weak accumulator.
8. **Persist snapshots**: save analysis/prediction/accumulator records as immutable historical snapshots (result status can be updated later).
9. **Track & report**: manual result verification updates outcome fields; analytics aggregates ROI/win-rate/calibration over settled records.

## Directory structure

```text
backend/app/
  config.py                 # Settings from env (pydantic-settings)
  domain/
    enums.py                # Wire-format enums shared with frontend
    models.py               # Pydantic API/domain contract models
  api/                      # FastAPI routers (health/fixtures/analysis/...)
  services/                 # analysis, probability, selection, accumulator, analytics
  providers/                # mock + api-football adapters behind a common interface
  repositories/             # Supabase/Postgres persistence

frontend/src/
  lib/types.ts              # TS contract (must match backend models/enums)
  app/                      # Next.js routes/pages
  components/               # UI components

supabase/
  migrations/               # SQL schema and RLS
  seed.sql                  # optional demo data

docs/                       # architecture/API/database/build plan
```

## Key design decisions

### Mock provider for local dev
The default provider is `mock` (`FOOTBALL_PROVIDER=mock`). This keeps the app runnable with no API keys and makes tests deterministic. The real provider is selected by env without code changes.

### Immutable snapshots
Predictions, odds captures, and accumulator snapshots are treated as historical records. A prediction stores the odds/probability/model version used at the time it was made. Later result settlement updates status/outcome, but does not rewrite the original prediction inputs.

### Independence approximation (disclosed)
Accumulator combined probability is calculated by multiplying individual leg probabilities. This assumes independence, which is not guaranteed (same league/day/team correlations). The API includes an explicit `independence_disclosure` field and the UI should display it.

### Experimental weights are not probabilities
Any heuristic/screening weights are decision-support only. They must not be labelled or stored as calibrated probabilities. Model-estimated probability, confidence/data quality, and EV are separate concepts.

### No forced accumulator
The optimiser targets `TARGET_ODDS` (default 5.0) within `ODDS_TOLERANCE`. If gates/combination rules are not met, the response is `recommended=false` with a clear reason. This is an expected, safe outcome.

### Contract sync
`backend/app/domain/models.py` and `frontend/src/lib/types.ts` are the wire contract. Enum values are lowercase/string values and must remain identical.
