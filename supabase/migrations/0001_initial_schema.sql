-- BoomPick initial schema
-- Apply with Supabase CLI or SQL editor. Safe to review before applying.
-- Designed for MVP personal use: transparent snapshots, no profitability claims.

begin;

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- updated_at trigger helper
-- ---------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- users (optional local mapping; Supabase Auth is source of truth for real auth)
-- ---------------------------------------------------------------------------
create table if not exists public.users (
  id uuid primary key default gen_random_uuid(),
  email text unique,
  display_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create trigger users_set_updated_at
before update on public.users
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- competitions / teams / fixtures
-- ---------------------------------------------------------------------------
create table if not exists public.competitions (
  id uuid primary key default gen_random_uuid(),
  provider text not null,
  provider_id text not null,
  name text not null,
  country text not null default '',
  season text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint competitions_provider_provider_id_key unique (provider, provider_id)
);

create trigger competitions_set_updated_at
before update on public.competitions
for each row execute function public.set_updated_at();

create table if not exists public.teams (
  id uuid primary key default gen_random_uuid(),
  provider text not null,
  provider_id text not null,
  competition_id uuid not null references public.competitions(id) on delete restrict,
  name text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint teams_provider_provider_id_key unique (provider, provider_id)
);

create index if not exists teams_competition_id_idx on public.teams (competition_id);

create trigger teams_set_updated_at
before update on public.teams
for each row execute function public.set_updated_at();

create table if not exists public.fixtures (
  id uuid primary key default gen_random_uuid(),
  provider text not null,
  provider_id text not null,
  competition_id uuid not null references public.competitions(id) on delete restrict,
  home_team_id uuid not null references public.teams(id) on delete restrict,
  away_team_id uuid not null references public.teams(id) on delete restrict,
  kickoff_time timestamptz not null,
  status text not null default 'scheduled'
    check (status in ('scheduled', 'live', 'finished', 'postponed', 'cancelled')),
  home_score integer,
  away_score integer,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint fixtures_provider_provider_id_key unique (provider, provider_id),
  constraint fixtures_home_away_distinct check (home_team_id <> away_team_id)
);

create index if not exists fixtures_kickoff_time_idx on public.fixtures (kickoff_time);
create index if not exists fixtures_competition_id_idx on public.fixtures (competition_id);
create index if not exists fixtures_status_idx on public.fixtures (status);
create index if not exists fixtures_home_team_id_idx on public.fixtures (home_team_id);
create index if not exists fixtures_away_team_id_idx on public.fixtures (away_team_id);

create trigger fixtures_set_updated_at
before update on public.fixtures
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- team match statistics (inputs to form/goal models)
-- ---------------------------------------------------------------------------
create table if not exists public.team_match_statistics (
  id uuid primary key default gen_random_uuid(),
  provider text not null,
  fixture_provider_id text not null,
  fixture_id uuid references public.fixtures(id) on delete restrict,
  team_id uuid not null references public.teams(id) on delete restrict,
  opponent_team_id uuid references public.teams(id) on delete restrict,
  competition_id uuid references public.competitions(id) on delete restrict,
  is_home boolean not null,
  match_date timestamptz not null,
  goals_for integer not null default 0 check (goals_for >= 0),
  goals_against integer not null default 0 check (goals_against >= 0),
  shots integer check (shots is null or shots >= 0),
  shots_on_target integer check (shots_on_target is null or shots_on_target >= 0),
  corners integer check (corners is null or corners >= 0),
  possession_pct numeric(5,2) check (possession_pct is null or (possession_pct >= 0 and possession_pct <= 100)),
  clean_sheet boolean,
  failed_to_score boolean,
  raw_stats jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint team_match_statistics_provider_fixture_team_key unique (provider, fixture_provider_id, team_id)
);

create index if not exists team_match_statistics_team_date_idx
  on public.team_match_statistics (team_id, match_date desc);
create index if not exists team_match_statistics_fixture_id_idx
  on public.team_match_statistics (fixture_id);
create index if not exists team_match_statistics_competition_id_idx
  on public.team_match_statistics (competition_id);

create trigger team_match_statistics_set_updated_at
before update on public.team_match_statistics
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- market odds snapshots (append-only by convention)
-- odds snapshot uniqueness includes captured_at
-- ---------------------------------------------------------------------------
create table if not exists public.market_odds (
  id uuid primary key default gen_random_uuid(),
  fixture_id uuid not null references public.fixtures(id) on delete restrict,
  bookmaker text not null,
  market text not null check (
    market in ('1x2', 'double_chance', 'over_1_5', 'over_2_5', 'over_3_5', 'under_2_5', 'under_3_5', 'btts')
  ),
  selection text not null check (
    selection in ('home', 'draw', 'away', 'home_or_draw', 'draw_or_away', 'home_or_away', 'over', 'under', 'yes', 'no')
  ),
  decimal_odds numeric(10,4) not null check (decimal_odds > 1),
  implied_probability numeric(8,6) check (implied_probability is null or (implied_probability > 0 and implied_probability <= 1)),
  captured_at timestamptz not null default now(),
  source text,
  raw_payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  constraint market_odds_snapshot_unique unique (fixture_id, bookmaker, market, selection, captured_at)
);

create index if not exists market_odds_fixture_market_idx on public.market_odds (fixture_id, market);
create index if not exists market_odds_captured_at_idx on public.market_odds (captured_at desc);
create index if not exists market_odds_fixture_captured_idx on public.market_odds (fixture_id, captured_at desc);

-- ---------------------------------------------------------------------------
-- analysis runs / analysis results
-- ---------------------------------------------------------------------------
create table if not exists public.analysis_runs (
  id uuid primary key default gen_random_uuid(),
  run_date date not null,
  provider text not null,
  model_version text not null,
  status text not null default 'running' check (status in ('running', 'completed', 'failed')),
  fixtures_retrieved integer not null default 0 check (fixtures_retrieved >= 0),
  fixtures_analysed integer not null default 0 check (fixtures_analysed >= 0),
  fixtures_skipped integer not null default 0 check (fixtures_skipped >= 0),
  qualifying_selections integer not null default 0 check (qualifying_selections >= 0),
  accumulator_recommended boolean not null default false,
  reasons jsonb not null default '[]'::jsonb,
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists analysis_runs_run_date_idx on public.analysis_runs (run_date desc);
create index if not exists analysis_runs_status_idx on public.analysis_runs (status);

create trigger analysis_runs_set_updated_at
before update on public.analysis_runs
for each row execute function public.set_updated_at();

create table if not exists public.analysis_results (
  id uuid primary key default gen_random_uuid(),
  analysis_run_id uuid references public.analysis_runs(id) on delete restrict,
  fixture_id uuid not null references public.fixtures(id) on delete restrict,
  status text not null default 'pending'
    check (status in ('pending', 'analysed', 'skipped', 'failed')),
  goal_expectancy_home numeric(6,4) check (goal_expectancy_home is null or goal_expectancy_home >= 0),
  goal_expectancy_away numeric(6,4) check (goal_expectancy_away is null or goal_expectancy_away >= 0),
  model_version text not null,
  data_quality jsonb not null default '{}'::jsonb,
  evidence jsonb not null default '[]'::jsonb,
  risks jsonb not null default '[]'::jsonb,
  skip_reason text,
  analysed_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint analysis_results_run_fixture_key unique (analysis_run_id, fixture_id)
);

create index if not exists analysis_results_fixture_analysed_idx
  on public.analysis_results (fixture_id, analysed_at desc);
create index if not exists analysis_results_run_id_idx on public.analysis_results (analysis_run_id);

create trigger analysis_results_set_updated_at
before update on public.analysis_results
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- predictions (immutable snapshots by convention; settlement fields may update)
-- ---------------------------------------------------------------------------
create table if not exists public.predictions (
  id uuid primary key default gen_random_uuid(),
  analysis_run_id uuid references public.analysis_runs(id) on delete restrict,
  analysis_result_id uuid references public.analysis_results(id) on delete restrict,
  fixture_id uuid not null references public.fixtures(id) on delete restrict,
  market_odds_id uuid references public.market_odds(id) on delete restrict,
  prediction_date date not null,
  market text not null check (
    market in ('1x2', 'double_chance', 'over_1_5', 'over_2_5', 'over_3_5', 'under_2_5', 'under_3_5', 'btts')
  ),
  selection text not null check (
    selection in ('home', 'draw', 'away', 'home_or_draw', 'draw_or_away', 'home_or_away', 'over', 'under', 'yes', 'no')
  ),
  bookmaker text not null,
  odds_decimal numeric(10,4) not null check (odds_decimal > 1),
  implied_probability numeric(8,6) not null check (implied_probability > 0 and implied_probability <= 1),
  estimated_probability numeric(8,6) not null check (estimated_probability >= 0 and estimated_probability <= 1),
  expected_value numeric(10,6) not null,
  confidence numeric(8,6) not null check (confidence >= 0 and confidence <= 1),
  data_completeness numeric(8,6) not null default 0 check (data_completeness >= 0 and data_completeness <= 1),
  status text not null default 'qualified' check (status in ('qualified', 'rejected')),
  reject_reasons jsonb not null default '[]'::jsonb,
  evidence jsonb not null default '[]'::jsonb,
  risks jsonb not null default '[]'::jsonb,
  model_version text not null,
  predicted_at timestamptz not null default now(),
  result_status text not null default 'pending'
    check (result_status in ('pending', 'won', 'lost', 'void', 'postponed', 'abandoned')),
  actual_outcome boolean,
  settled_at timestamptz,
  settlement_source text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists predictions_prediction_date_idx on public.predictions (prediction_date desc);
create index if not exists predictions_fixture_id_idx on public.predictions (fixture_id);
create index if not exists predictions_result_status_idx on public.predictions (result_status);
create index if not exists predictions_market_idx on public.predictions (market);
create index if not exists predictions_predicted_at_idx on public.predictions (predicted_at desc);

create trigger predictions_set_updated_at
before update on public.predictions
for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- accumulators / accumulator selections
-- ---------------------------------------------------------------------------
create table if not exists public.accumulators (
  id uuid primary key default gen_random_uuid(),
  analysis_run_id uuid references public.analysis_runs(id) on delete restrict,
  prediction_date date not null,
  target_odds numeric(10,4) not null check (target_odds > 1),
  recommended boolean not null default false,
  reason text,
  combined_odds numeric(12,6) not null default 0 check (combined_odds >= 0),
  estimated_probability numeric(10,8) not null default 0 check (estimated_probability >= 0 and estimated_probability <= 1),
  expected_return numeric(12,4) not null default 0,
  stake numeric(12,4) not null default 0 check (stake >= 0),
  selection_count integer not null default 0 check (selection_count >= 0),
  risk_flags jsonb not null default '[]'::jsonb,
  independence_disclosure text not null default 'Accumulator probability is an approximation: it multiplies individual probabilities and assumes independence, which is not guaranteed.',
  model_version text not null,
  saved boolean not null default false,
  result_status text not null default 'pending'
    check (result_status in ('pending', 'won', 'lost', 'void', 'partially_void')),
  settled_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists accumulators_prediction_date_idx on public.accumulators (prediction_date desc);
create index if not exists accumulators_recommended_idx on public.accumulators (recommended);
create index if not exists accumulators_result_status_idx on public.accumulators (result_status);

create trigger accumulators_set_updated_at
before update on public.accumulators
for each row execute function public.set_updated_at();

create table if not exists public.accumulator_selections (
  id uuid primary key default gen_random_uuid(),
  accumulator_id uuid not null references public.accumulators(id) on delete cascade,
  prediction_id uuid references public.predictions(id) on delete restrict,
  fixture_id uuid not null references public.fixtures(id) on delete restrict,
  leg_order integer not null check (leg_order > 0),
  fixture_label text not null,
  market text not null check (
    market in ('1x2', 'double_chance', 'over_1_5', 'over_2_5', 'over_3_5', 'under_2_5', 'under_3_5', 'btts')
  ),
  selection text not null check (
    selection in ('home', 'draw', 'away', 'home_or_draw', 'draw_or_away', 'home_or_away', 'over', 'under', 'yes', 'no')
  ),
  odds_decimal numeric(10,4) not null check (odds_decimal > 1),
  estimated_probability numeric(10,8) not null check (estimated_probability >= 0 and estimated_probability <= 1),
  reason text not null default '',
  created_at timestamptz not null default now(),
  constraint accumulator_selections_leg_order_key unique (accumulator_id, leg_order)
);

create index if not exists accumulator_selections_accumulator_id_idx on public.accumulator_selections (accumulator_id);
create index if not exists accumulator_selections_prediction_id_idx on public.accumulator_selections (prediction_id);
create index if not exists accumulator_selections_fixture_id_idx on public.accumulator_selections (fixture_id);
create unique index if not exists accumulator_selections_accumulator_prediction_uidx
  on public.accumulator_selections (accumulator_id, prediction_id)
  where prediction_id is not null;

commit;
