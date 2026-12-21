-- Row Level Security for BoomPick (personal-use MVP).
--
-- Intent:
-- - RLS is ENABLED on all application tables.
-- - No permissive policies are granted to anon/authenticated by default.
-- - Supabase service_role bypasses RLS and is used only by trusted backend code.
-- - Future multi-user/subscriber access should be added via explicit policies.

begin;

-- Enable RLS on all public tables
alter table public.users enable row level security;
alter table public.competitions enable row level security;
alter table public.teams enable row level security;
alter table public.fixtures enable row level security;
alter table public.team_match_statistics enable row level security;
alter table public.market_odds enable row level security;
alter table public.analysis_runs enable row level security;
alter table public.analysis_results enable row level security;
alter table public.predictions enable row level security;
alter table public.accumulators enable row level security;
alter table public.accumulator_selections enable row level security;

-- Force RLS for table owners too (defensive; service_role still bypasses RLS).
alter table public.users force row level security;
alter table public.competitions force row level security;
alter table public.teams force row level security;
alter table public.fixtures force row level security;
alter table public.team_match_statistics force row level security;
alter table public.market_odds force row level security;
alter table public.analysis_runs force row level security;
alter table public.analysis_results force row level security;
alter table public.predictions force row level security;
alter table public.accumulators force row level security;
alter table public.accumulator_selections force row level security;

-- No policies are created for anon/authenticated in the MVP.
-- This keeps data private by default when using public Supabase keys.

-- ---------------------------------------------------------------------------
-- Example future policies (DO NOT enable blindly; adapt to real auth model)
-- ---------------------------------------------------------------------------
-- If/when BoomPick becomes multi-user, add an ownership column (e.g. user_id uuid)
-- to user-owned tables and create policies like:
--
-- create policy "users_read_own_profile"
-- on public.users
-- for select
-- to authenticated
-- using (id = auth.uid());
--
-- create policy "users_update_own_profile"
-- on public.users
-- for update
-- to authenticated
-- using (id = auth.uid())
-- with check (id = auth.uid());
--
-- For read-only shared football data (competitions/teams/fixtures/stats/odds),
-- you might allow authenticated reads:
--
-- create policy "authenticated_read_competitions"
-- on public.competitions
-- for select
-- to authenticated
-- using (true);
--
-- Repeat for teams/fixtures/team_match_statistics/market_odds/analysis_results
-- only if those tables are safe to expose to subscribers.
--
-- For user-owned predictions/accumulators (future schema would include user_id):
-- create policy "read_own_predictions"
-- on public.predictions
-- for select
-- to authenticated
-- using (user_id = auth.uid());
--
-- Keep writes restricted to backend service_role unless you intentionally support
-- client-side writes with strict checks.

commit;
