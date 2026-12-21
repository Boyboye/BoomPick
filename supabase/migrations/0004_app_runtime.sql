-- Migration 0004: runtime snapshot columns/tables for the FastAPI Supabase repository.
-- Apply after 0001-0003.

begin;

-- Analysis results are keyed by fixture for the service layer.
alter table public.analysis_results
  add column if not exists payload_json jsonb not null default '{}'::jsonb,
  add column if not exists updated_at timestamptz not null default now();

create table if not exists public.analysis_snapshots (
  fixture_id text primary key,
  model_version text not null default 'poisson-v1',
  status text not null default 'pending',
  skip_reason text,
  payload_json jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);
alter table public.analysis_snapshots enable row level security;
alter table public.analysis_snapshots force row level security;

create table if not exists public.selection_snapshots (
  id text primary key,
  fixture_id text not null,
  kickoff_time timestamptz not null,
  payload_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
alter table public.selection_snapshots enable row level security;
alter table public.selection_snapshots force row level security;

create table if not exists public.accumulator_snapshots (
  id text primary key,
  prediction_date date not null,
  payload_json jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
alter table public.accumulator_snapshots enable row level security;
alter table public.accumulator_snapshots force row level security;

alter table public.predictions
  add column if not exists fair_odds_decimal numeric(10,4),
  add column if not exists kickoff_at timestamptz,
  add column if not exists snapshot_json jsonb not null default '{}'::jsonb;

-- No prediction may be logged at or after kickoff. The service also enforces this;
-- the database trigger makes it impossible to bypass via a direct write.
create or replace function public.enforce_prediction_pre_kickoff()
returns trigger
language plpgsql
as $$
begin
  if new.kickoff_at is not null
     and new.predicted_at is not null
     and new.kickoff_at <= new.predicted_at then
    raise exception 'Predictions must be logged before kickoff';
  end if;
  return new;
end;
$$;

drop trigger if exists predictions_pre_kickoff_guard on public.predictions;
create trigger predictions_pre_kickoff_guard
before insert on public.predictions
for each row execute function public.enforce_prediction_pre_kickoff();

create unique index if not exists predictions_app_id_key on public.predictions (id);
create index if not exists predictions_is_sandbox_idx on public.predictions (is_sandbox);

commit;
