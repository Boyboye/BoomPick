-- Migration 0005: make Supabase schema accept BoomPick's stable string IDs.
-- The FastAPI provider uses IDs like c39/t123/f456; the initial schema declared
-- those columns as uuid. Convert them to text and drop FKs that would reject
-- the string IDs. Service-role writes remain server-only via RLS.

begin;

-- Drop dependent FK constraints so columns can be widened to text.
do $$
declare
  r record;
begin
  for r in
    select conrelid::regclass as tbl, conname
    from pg_constraint
    where contype = 'f'
      and connamespace = 'public'::regnamespace
      and (
        conrelid in (
          'public.teams'::regclass,
          'public.fixtures'::regclass,
          'public.team_match_statistics'::regclass,
          'public.market_odds'::regclass,
          'public.analysis_results'::regclass,
          'public.predictions'::regclass,
          'public.accumulators'::regclass,
          'public.accumulator_selections'::regclass
        )
      )
  loop
    execute format('alter table %s drop constraint if exists %I', r.tbl, r.conname);
  end loop;
end $$;

alter table public.teams
  alter column id type text using id::text,
  alter column competition_id type text using competition_id::text;

alter table public.fixtures
  alter column id type text using id::text,
  alter column competition_id type text using competition_id::text,
  alter column home_team_id type text using home_team_id::text,
  alter column away_team_id type text using away_team_id::text;

alter table public.team_match_statistics
  alter column fixture_id type text using fixture_id::text,
  alter column team_id type text using team_id::text,
  alter column opponent_team_id type text using opponent_team_id::text,
  alter column competition_id type text using competition_id::text;

alter table public.market_odds
  alter column fixture_id type text using fixture_id::text;

alter table public.analysis_results
  alter column fixture_id type text using fixture_id::text,
  alter column analysis_run_id type text using analysis_run_id::text;

create unique index if not exists analysis_results_fixture_app_key
  on public.analysis_results (fixture_id);

alter table public.predictions
  alter column id type text using id::text,
  alter column fixture_id type text using fixture_id::text,
  alter column market_odds_id type text using market_odds_id::text,
  alter column analysis_run_id type text using analysis_run_id::text,
  alter column analysis_result_id type text using analysis_result_id::text;

alter table public.accumulators
  alter column id type text using id::text,
  alter column analysis_run_id type text using analysis_run_id::text;

alter table public.accumulator_selections
  alter column accumulator_id type text using accumulator_id::text,
  alter column prediction_id type text using prediction_id::text,
  alter column fixture_id type text using fixture_id::text;

alter table public.competitions
  alter column id type text using id::text;

-- Ensure the runtime snapshot tables remain text (in case older migration differs).
alter table public.analysis_snapshots
  alter column fixture_id type text using fixture_id::text;

alter table public.selection_snapshots
  alter column fixture_id type text using fixture_id::text;

-- Keep uniqueness guarantees without FK enforcement.
create unique index if not exists competitions_provider_provider_id_key2
  on public.competitions (provider, provider_id);
create unique index if not exists teams_provider_provider_id_key2
  on public.teams (provider, provider_id);
create unique index if not exists fixtures_provider_provider_id_key2
  on public.fixtures (provider, provider_id);
create unique index if not exists prediction_app_snapshot_key
  on public.predictions (id, prediction_date, market, selection);

commit;
