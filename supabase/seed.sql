-- Optional demo seed data for local development.
-- Safe to re-run: uses ON CONFLICT DO NOTHING.
-- This is NOT required for the mock provider; it only demonstrates schema shape.

begin;

insert into public.competitions (id, provider, provider_id, name, country, season)
values
  ('11111111-1111-1111-1111-111111111111', 'mock', 'epl', 'Premier League', 'England', '2025/2026'),
  ('22222222-2222-2222-2222-222222222222', 'mock', 'laliga', 'La Liga', 'Spain', '2025/2026')
on conflict (provider, provider_id) do nothing;

insert into public.teams (id, provider, provider_id, competition_id, name)
values
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa1', 'mock', 'ars', '11111111-1111-1111-1111-111111111111', 'Arsenal'),
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa2', 'mock', 'che', '11111111-1111-1111-1111-111111111111', 'Chelsea'),
  ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb1', 'mock', 'bar', '22222222-2222-2222-2222-222222222222', 'Barcelona'),
  ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb2', 'mock', 'sev', '22222222-2222-2222-2222-222222222222', 'Sevilla')
on conflict (provider, provider_id) do nothing;

insert into public.fixtures (
  id, provider, provider_id, competition_id, home_team_id, away_team_id,
  kickoff_time, status, home_score, away_score
)
values
  (
    'f1111111-1111-1111-1111-111111111111',
    'mock',
    'fix-ars-che-001',
    '11111111-1111-1111-1111-111111111111',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa1',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaa2',
    '2026-12-15 17:30:00+00',
    'scheduled',
    null,
    null
  ),
  (
    'f2222222-2222-2222-2222-222222222222',
    'mock',
    'fix-bar-sev-001',
    '22222222-2222-2222-2222-222222222222',
    'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb1',
    'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbb2',
    '2026-12-15 20:00:00+00',
    'scheduled',
    null,
    null
  )
on conflict (provider, provider_id) do nothing;

commit;
