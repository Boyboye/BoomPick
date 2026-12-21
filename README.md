# BoomPick

BoomPick is a private, personal-use football intelligence workspace. It collects upcoming fixtures, analyses recent form and goals, estimates market probabilities with a transparent Poisson model (`poisson-v1`), compares available bookmaker odds, and keeps an immutable pre-kickoff prediction ledger with automated settlement and honest performance metrics.

The authoritative scope is [`docs/PRD.md`](docs/PRD.md) and [`docs/BUILD-PLAN.md`](docs/BUILD-PLAN.md). This repository builds on the existing scaffold rather than starting fresh.

## Version one scope

Included:

- Fixture collection for nine top European domestic leagues via API-Football: EPL (39), La Liga (140), Serie A (135), Bundesliga (78), Ligue 1 (61), Eredivisie (88), Primeira Liga (94), Scottish Premiership (179), Belgian Pro League (144).
- Historical match results with missing values kept as missing, never `0`.
- Match analysis: recent form, home/away scoring and conceding averages, team strength, and data-quality notes.
- Poisson probabilities across the four v1 market groups: 1X2, double chance, over/under goals, and draw no bet.
- Odds evaluation: implied probability, fair odds, and expected value, with every price labelled by its actual bookmaker source.
- Manual odds entry only when live SportyBet odds are unavailable; manual entries are labelled `SportyBet (Manual)` and other bookmakers are never mislabelled.
- Immutable pre-kickoff prediction snapshots, automated result settlement, prediction history, performance dashboard, and automation run log.
- Private access with Supabase Auth; server-only Supabase Postgres writes through the service role.
- Scheduled deployment target: Vercel frontend + Render backend + GitHub Actions cron.

Not in Version one: accumulator builder, SportyBet live odds, machine learning, payments/subscriptions, notifications, user accounts beyond the founder workspace, native mobile apps, or guaranteed daily picks.

## Integrity rules

- No duplicate fixtures: sync updates by provider ID.
- No predictions after kickoff: enforced in the service and by a Postgres trigger.
- No silent edits to logged predictions: only settlement fields may change.
- No missing stats treated as zero: incomplete fixtures are skipped with a plain-English reason.
- High probability is not positive EV: EV is calculated against the bookmaker's implied probability.
- Zero qualifying selections is a valid outcome; no picks are forced.
- Losses are preserved alongside wins in history and performance metrics.

## Repository layout

```text
backend/                 FastAPI service, domain logic, provider/repository adapters
frontend/                Next.js 16 App Router UI (mobile-first)
supabase/migrations/     Postgres schema, RLS, and runtime alignment SQL
docs/                    PRD, build plan, UI foundation, API/DB notes
.github/workflows/       CI, daily cron pipeline, Render deploy hook trigger
render.yaml              Render backend service definition
vercel.json              Vercel frontend project definition
.env.example             Root environment template
```

## Local development (mock data, no secrets)

Backend:

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. The mock backend uses `AUTH_MODE=local`, `FOOTBALL_PROVIDER=mock`, and SQLite by default. Sign in with `founder@boompick.local` / `boompick-dev`.

On Windows/OneDrive, `uv sync` can fail with `Access is denied`. Use an external venv path:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA\Temp\opencode\boompick-venv"
python -m uv sync
python -m uv run uvicorn app.main:app --reload --port 8000
```

## Hosted configuration

### Supabase

1. Create a Supabase project.
2. Apply migrations in order: `0001_initial_schema.sql`, `0002_row_level_security.sql`, `0003_mvp_integrity_and_automation.sql`, `0004_app_runtime.sql`, `0005_app_string_ids.sql`.
3. Create the founder user in Supabase Auth.
4. Keep `SUPABASE_SERVICE_KEY` server-side only. RLS is enabled with no anon/authenticated policies, so all application data stays behind the backend service role.
5. The browser only receives `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`.

### Backend (Render)

`render.yaml` defines a Python web service rooted at `backend/`. Set these secrets in Render:

- `API_FOOTBALL_KEY`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_KEY`
- `SUPABASE_ANON_KEY` (optional; used to validate bearer tokens)
- `CRON_SECRET`
- `CORS_ORIGINS` (the Vercel frontend origin)

Render uses `AUTH_MODE=supabase`, `REPOSITORY_BACKEND=supabase`, and `FOOTBALL_PROVIDER=api-football` from the service definition.

### Frontend (Vercel)

Import the repository with root directory `frontend`. Set:

- `BACKEND_URL` — the Render service URL, e.g. `https://boompick-api.onrender.com`
- `NEXT_PUBLIC_AUTH_MODE=supabase`
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`

`BACKEND_URL` is used by Next.js rewrites on the server; only `NEXT_PUBLIC_*` values reach the browser bundle.

### Scheduled pipeline (GitHub Actions)

`.github/workflows/daily-analysis.yml` calls the Render backend at 06:00 UTC for analysis and 21:00 UTC for settlement. Set repository secrets:

- `BACKEND_URL`
- `CRON_SECRET` — must match the backend secret
- `RENDER_DEPLOY_HOOK` — used by `.github/workflows/deploy-backend.yml` to redeploy after backend changes

## Configuration reference

See [`.env.example`](.env.example), [`backend/.env.example`](backend/.env.example), and [`frontend/.env.example`](frontend/.env.example). Key server settings:

- `AUTH_MODE=supabase|local`
- `FOOTBALL_PROVIDER=api-football|mock`
- `REPOSITORY_BACKEND=auto|supabase|sqlite|memory`
- `API_FOOTBALL_KEY`, `API_FOOTBALL_SEASON`, `API_FOOTBALL_LEAGUE_IDS`
- `MIN_SELECTION_PROBABILITY`, `MIN_EXPECTED_VALUE`, `MIN_CONFIDENCE`
- `CRON_SECRET`, `CORS_ORIGINS`

## Checks

```bash
cd backend
python -m uv run ruff check app tests
python -m uv run pytest -q

cd ../frontend
npm run typecheck
npm run lint
npm run build
```

CI runs frontend typecheck/build and backend pytest on pushes and pull requests to `main`.

## API summary

Backend routes are under `/api/`:

- `GET /api/health`
- `GET|POST /api/auth/session|login|logout`
- `GET /api/fixtures?date=`
- `POST /api/analysis/run?date=`
- `GET /api/analysis/{fixture_id}`
- `POST /api/fixtures/{fixture_id}/odds`
- `GET /api/selections?date=&sort=`
- `GET /api/predictions?date=&result=&market=`
- `PATCH /api/predictions/{id}/result`
- `GET /api/analytics?period=`
- `GET /api/automation/runs`
- `POST /api/automation/run`
- `POST /api/automation/settle`

See [`docs/API.md`](docs/API.md) for request/response details.
