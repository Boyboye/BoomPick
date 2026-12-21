-- Migration 0003: MVP alignment (Draw No Bet market, automation_runs, kobo money fields, and immutability rules).

begin;

-- 1. Support draw_no_bet in market checks
alter table public.market_odds drop constraint if exists market_odds_market_check;
alter table public.market_odds add constraint market_odds_market_check check (
  market in ('1x2', 'double_chance', 'over_1_5', 'over_2_5', 'over_3_5', 'under_2_5', 'under_3_5', 'draw_no_bet', 'btts')
);

alter table public.predictions drop constraint if exists predictions_market_check;
alter table public.predictions add constraint predictions_market_check check (
  market in ('1x2', 'double_chance', 'over_1_5', 'over_2_5', 'over_3_5', 'under_2_5', 'under_3_5', 'draw_no_bet', 'btts')
);

alter table public.accumulator_selections drop constraint if exists accumulator_selections_market_check;
alter table public.accumulator_selections add constraint accumulator_selections_market_check check (
  market in ('1x2', 'double_chance', 'over_1_5', 'over_2_5', 'over_3_5', 'under_2_5', 'under_3_5', 'draw_no_bet', 'btts')
);

-- 2. Add integer kobo columns and settlement audit fields on predictions
alter table public.predictions
  add column if not exists fair_odds numeric(10,4),
  add column if not exists stake_kobo bigint not null default 100000 check (stake_kobo >= 0),
  add column if not exists profit_loss_kobo bigint,
  add column if not exists final_home_score integer,
  add column if not exists final_away_score integer,
  add column if not exists is_sandbox boolean not null default false;

-- 3. Prevent editing immutable pre-kickoff snapshot fields on predictions
create or replace function public.enforce_prediction_immutability()
returns trigger
language plpgsql
as $$
begin
  if new.fixture_id <> old.fixture_id
     or new.market <> old.market
     or new.selection <> old.selection
     or new.bookmaker <> old.bookmaker
     or new.odds_decimal <> old.odds_decimal
     or new.estimated_probability <> old.estimated_probability
     or new.model_version <> old.model_version
     or new.predicted_at <> old.predicted_at then
    raise exception 'Pre-kickoff prediction snapshot fields are immutable';
  end if;
  return new;
end;
$$;

drop trigger if exists predictions_immutable_snapshot on public.predictions;
create trigger predictions_immutable_snapshot
before update on public.predictions
for each row execute function public.enforce_prediction_immutability();

-- 4. Automation runs log table
create table if not exists public.automation_runs (
  id uuid primary key default gen_random_uuid(),
  job_type text not null,
  target_date date not null,
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  status text not null check (status in ('running', 'success', 'partial', 'failed')),
  fixtures_fetched integer not null default 0,
  fixtures_analysed integer not null default 0,
  fixtures_skipped integer not null default 0,
  predictions_logged integer not null default 0,
  predictions_settled integer not null default 0,
  error_summary text
);

alter table public.automation_runs enable row level security;
alter table public.automation_runs force row level security;

commit;
