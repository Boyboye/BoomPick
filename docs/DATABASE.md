# Database (Supabase Postgres)

This document describes the SQL schema in `supabase/migrations/`. The schema is designed for the BoomPick MVP: fixture ingestion, analysis snapshots, selection/prediction tracking, accumulator construction, and basic analytics.

## Design goals

- **Immutable snapshots:** odds captures and prediction records represent what was known/predicted at the time. Result settlement updates status/outcome fields; it should not rewrite the original odds/probability/model snapshot.
- **Traceability:** predictions link to fixtures, markets/selections, odds snapshots, and model version.
- **Auditability:** analysis runs/results store evidence, risks, data quality and skip reasons.
- **Personal-use safety:** RLS is enabled on all tables. No public policies are created; `service_role` bypasses RLS for backend jobs. Example authenticated-user policies are included as comments for a future subscription product.
- **Provider-agnostic IDs:** store provider IDs and internal UUIDs. Provider IDs are unique per entity where appropriate.

## Migrations

- `0001_initial_schema.sql` — extensions, enums/checks, tables, indexes, updated-at trigger.
- `0002_row_level_security.sql` — enable RLS and (commented) example policies.

Apply in order.

## Tables

### `users`
Purpose: optional local record for future auth/subscription mapping (Supabase Auth is the source of truth for real auth).

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | default `gen_random_uuid()`; may be set to Supabase auth user id in future |
| email | text | unique, nullable for service-only setups |
| display_name | text | optional |
| created_at | timestamptz | default `now()` |
| updated_at | timestamptz | trigger-maintained |

Indexes: unique email.

### `competitions`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| provider | text | e.g. `mock`, `api-football` |
| provider_id | text | provider's competition id |
| name | text | |
| country | text | |
| season | text | |
| created_at/updated_at | timestamptz | |

Constraints/indexes: unique `(provider, provider_id)`.

### `teams`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| provider | text | |
| provider_id | text | |
| competition_id | uuid FK -> competitions.id | `ON DELETE RESTRICT` |
| name | text | |
| created_at/updated_at | timestamptz | |

Constraints/indexes: unique `(provider, provider_id)`, index on `competition_id`.

### `fixtures`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| provider | text | |
| provider_id | text | |
| competition_id | uuid FK | restrict |
| home_team_id | uuid FK -> teams.id | restrict |
| away_team_id | uuid FK -> teams.id | restrict |
| kickoff_time | timestamptz | |
| status | text | check constraint (`scheduled/live/finished/postponed/cancelled`) |
| home_score | int | nullable |
| away_score | int | nullable |
| created_at/updated_at | timestamptz | |

Constraints/indexes: unique `(provider, provider_id)`, indexes on `kickoff_time`, `competition_id`, `status`, `(home_team_id, away_team_id)`.

### `team_match_statistics`
Stores per-team match stats used by analysis. Can hold recent/historical matches.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| provider | text | |
| fixture_provider_id | text | source fixture id from provider |
| fixture_id | uuid FK -> fixtures.id | nullable (historical row may not be in fixtures table) |
| team_id | uuid FK -> teams.id | |
| opponent_team_id | uuid FK -> teams.id | nullable |
| competition_id | uuid FK -> competitions.id | nullable |
| is_home | boolean | |
| match_date | timestamptz | |
| goals_for | int | |
| goals_against | int | |
| shots | int | nullable |
| shots_on_target | int | nullable |
| corners | int | nullable |
| possession_pct | numeric(5,2) | nullable |
| clean_sheet | boolean | nullable |
| failed_to_score | boolean | nullable |
| raw_stats | jsonb | provider-specific payload |
| created_at/updated_at | timestamptz | |

Constraints/indexes: unique `(provider, fixture_provider_id, team_id)` for idempotent ingestion; indexes on `(team_id, match_date desc)`, `competition_id`.

### `market_odds` (odds snapshots)
Immutable odds capture rows. The "odds snapshot" concept is represented by `captured_at` and a uniqueness constraint.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| fixture_id | uuid FK -> fixtures.id | restrict |
| bookmaker | text | |
| market | text | check matches domain enum values |
| selection | text | check matches domain enum values |
| decimal_odds | numeric(10,4) | > 1 |
| implied_probability | numeric(8,6) | optional stored convenience |
| captured_at | timestamptz | snapshot timestamp |
| source | text | provider/bookmaker source |
| raw_payload | jsonb | optional |
| created_at | timestamptz | |

Constraints/indexes: unique `(fixture_id, bookmaker, market, selection, captured_at)` to prevent duplicate snapshots; indexes on `(fixture_id, market)`, `captured_at`. Rows should be treated as append-only snapshots.

### `analysis_runs`
One row per analysis execution (manual run or scheduled job).

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| run_date | date | target date analysed |
| provider | text | |
| model_version | text | |
| status | text | `running/completed/failed` |
| fixtures_retrieved | int | |
| fixtures_analysed | int | |
| fixtures_skipped | int | |
| qualifying_selections | int | |
| accumulator_recommended | boolean | |
| reasons | jsonb | string array |
| started_at | timestamptz | |
| completed_at | timestamptz | nullable |
| created_at/updated_at | timestamptz | |

Indexes: `(run_date desc)`, `status`.

### `analysis_results`
Per-fixture analysis snapshot (latest or historical by run).

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| analysis_run_id | uuid FK -> analysis_runs.id | nullable |
| fixture_id | uuid FK -> fixtures.id | restrict |
| status | text | `pending/analysed/skipped/failed` |
| goal_expectancy_home | numeric(6,4) | nullable when skipped/failed |
| goal_expectancy_away | numeric(6,4) | nullable |
| model_version | text | |
| data_quality | jsonb | `DataQuality` shape |
| evidence | jsonb | string array |
| risks | jsonb | string array |
| skip_reason | text | nullable |
| analysed_at | timestamptz | |
| created_at/updated_at | timestamptz | |

Constraints/indexes: index `(fixture_id, analysed_at desc)`, unique optional `(analysis_run_id, fixture_id)` when run id present.

### `predictions`
Immutable selection/prediction snapshot. This is the core tracking record.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| analysis_run_id | uuid FK -> analysis_runs.id | nullable |
| analysis_result_id | uuid FK -> analysis_results.id | nullable |
| fixture_id | uuid FK -> fixtures.id | restrict |
| market_odds_id | uuid FK -> market_odds.id | nullable/restrict; links odds snapshot |
| prediction_date | date | |
| market | text | enum check |
| selection | text | enum check |
| bookmaker | text | |
| odds_decimal | numeric(10,4) | snapshot odds |
| implied_probability | numeric(8,6) | snapshot |
| estimated_probability | numeric(8,6) | model estimate snapshot |
| expected_value | numeric(10,6) | snapshot |
| confidence | numeric(8,6) | 0..1 |
| data_completeness | numeric(8,6) | 0..1 |
| status | text | `qualified/rejected` |
| reject_reasons | jsonb | string array |
| evidence | jsonb | string array |
| risks | jsonb | string array |
| model_version | text | |
| predicted_at | timestamptz | immutable creation time |
| result_status | text | `pending/won/lost/void/postponed/abandoned` |
| actual_outcome | boolean | nullable |
| settled_at | timestamptz | nullable |
| settlement_source | text | e.g. `manual` |
| created_at/updated_at | timestamptz | |

Constraints/indexes: indexes on `(prediction_date desc)`, `fixture_id`, `result_status`, `market`. Recommended uniqueness for idempotent saves: `(fixture_id, market, selection, bookmaker, odds_decimal, model_version, prediction_date)` (implementation may choose stricter key).

### `accumulators`
Accumulator header/snapshot.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| analysis_run_id | uuid FK -> analysis_runs.id | nullable |
| prediction_date | date | |
| target_odds | numeric(10,4) | |
| recommended | boolean | |
| reason | text | nullable (especially when not recommended) |
| combined_odds | numeric(12,6) | 0 when not recommended |
| estimated_probability | numeric(10,8) | approximation |
| expected_return | numeric(12,4) | |
| stake | numeric(12,4) | |
| selection_count | int | |
| risk_flags | jsonb | string array |
| independence_disclosure | text | |
| model_version | text | |
| saved | boolean | |
| result_status | text | pending/won/lost/void/partial |
| settled_at | timestamptz | nullable |
| created_at/updated_at | timestamptz | |

Indexes: `(prediction_date desc)`, `recommended`, `result_status`.

### `accumulator_selections`
Join table from accumulator to prediction legs (captures leg snapshot fields too).

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| accumulator_id | uuid FK -> accumulators.id | `ON DELETE CASCADE` |
| prediction_id | uuid FK -> predictions.id | nullable/restrict |
| fixture_id | uuid FK -> fixtures.id | restrict |
| leg_order | int | 1-based |
| fixture_label | text | snapshot label |
| market | text | |
| selection | text | |
| odds_decimal | numeric(10,4) | |
| estimated_probability | numeric(10,8) | |
| reason | text | |
| created_at | timestamptz | |

Constraints/indexes: unique `(accumulator_id, leg_order)`, unique `(accumulator_id, prediction_id)` when prediction_id not null; index on `prediction_id`.

## RLS policy intent

RLS is enabled on all public tables (`0002_row_level_security.sql`).

- **Current MVP (personal use):** no permissive policies for `anon`/`authenticated`. This means client-side keys cannot read/write data unless a policy is added.
- **Backend access:** the Supabase `service_role` key bypasses RLS and is intended for server-side/backend use only. Never expose it to the browser.
- **Future authenticated access:** the migration includes commented example policies showing how to restrict reads/writes to an authenticated user (e.g., `user_id = auth.uid()`), to be used when subscriptions/multi-user support are added.

## Immutability / update rules

- `market_odds`: append-only snapshots. Do not update odds values after capture; insert a new snapshot.
- `predictions`: treat prediction-time fields (odds, probabilities, evidence, model_version, predicted_at) as immutable. Allow updates only to settlement/result fields (`result_status`, `actual_outcome`, `settled_at`, `settlement_source`, `updated_at`).
- `analysis_results`: append new result rows per run; avoid mutating historical evidence.
- `accumulators`/`accumulator_selections`: snapshot at creation. Settlement status may be updated.

These rules are enforced by convention in the application; DB triggers/policies can be tightened later if needed.

## Caching strategy

- **Fixture/provider cache:** store normalized fixtures/teams/competitions in DB; refresh by provider+provider_id upsert.
- **Odds snapshots:** keep time-stamped captures (`captured_at`) rather than overwriting latest odds, so historical predictions can reference the odds used.
- **Analysis cache:** one `analysis_results` row per fixture per run (or latest by `analysed_at`); API can return latest unless a specific run is requested.
- **Analytics:** compute from settled predictions/accumulators; add materialized views only after MVP if query cost justifies it.

## Notes

- Numeric types are used for odds/probabilities/profit to avoid floating point rounding in money/probability reporting.
- JSONB is used for evidence/risk/data-quality payloads to keep the schema flexible while preserving the API contract.
- The schema includes both `analysis_runs` and `analysis_results` for observability; they map to the PRD's "analysis and evidence" and "prediction tracking" needs.
