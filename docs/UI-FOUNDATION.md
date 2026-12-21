# UI Foundation — Football Intelligence Platform (BoomPick)

This document defines the visual tokens, mobile-first navigation, responsive data patterns, and honest UI states before Phase 1 implementation begins. It aligns with [PRD.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/docs/PRD.md) and [BUILD-PLAN.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/docs/BUILD-PLAN.md), and builds on the existing theme tokens already present in [globals.css](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/frontend/src/app/globals.css) and [ui.tsx](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/frontend/src/components/ui.tsx).

---

## 1. Design Principles

1. **Cheap Android phone & slow-data first:** Design every screen for a `360px`-wide screen on 3G/slow mobile data. Use system fonts (zero font downloads), light markup, and text/table-first layouts before any heavy charts.
2. **Honesty over hype:** Probabilities are statistical estimates, never guarantees. Empty states (`"No qualifying selections today"`), skipped-match reasons, and losses must be as legible as wins.
3. **One-handed mobile scanning:** Primary navigation lives in a bottom tab bar on phones; match lists stack vertically into clean cards instead of forcing horizontal table scrolling.
4. **Aligned numbers:** Every probability, decimal odd, ROI, and Brier score uses `tabular-nums` (`.mono`) so figures line up cleanly for fast comparison.

---

## 2. Visual Tokens (from `globals.css`)

Keep the existing dark slate and mint-green palette from [globals.css](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/frontend/src/app/globals.css):

| Token | Value | Use |
|---|---|---|
| `--bg` | `#0b1118` | App canvas background |
| `--bg-panel` | `#121a24` | Cards, panels, sidebar, bottom tab bar |
| `--bg-panel-alt` | `#172231` | Secondary surface / alternating rows |
| `--bg-elevated` | `#1b2838` | Modals, icon wells, elevated controls |
| `--border` | `#243447` | Default 1px borders and dividers |
| `--border-strong` | `#35506b` | Dashed empty-state borders, focus/hover borders |
| `--text` | `#e6edf5` | Primary headings, team names, values |
| `--text-muted` | `#93a4b8` | Labels, secondary copy, table headers |
| `--text-soft` | `#6f8298` | Metadata, timestamps, disclaimers |
| `--accent` | `#3dd68c` | Active nav, positive EV, won status, primary actions |
| `--danger` | `#f87171` | Lost status, errors, backend offline |
| `--warn` | `#fbbf24` | Skipped/incomplete data warnings, pending/partial states |
| `--info` | `#60a5fa` | Neutral model/info indicators, void status |

- **Typography:** System sans-serif stack (`ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial`), antialiased, with `font-variant-numeric: tabular-nums` on all numeric figures.
- **Radius & Borders:** `12px` (`rounded-xl`) for cards/sections, `8px` (`rounded-lg`) for nested boxes, `1px solid var(--border)` instead of heavy drop shadows.

---

## 3. Navigation & App Shell

### Desktop (`>= 1024px`)
- **Left Sidebar (`w-60`):** Brand mark (`BoomPick`), Version 1 workspace links, and a concise footer note reminding that probabilities are estimates and `"No qualifying selections"` is valid.
- **Top Header (`h-16`):** Current workspace context and live backend/model status badge (`ok`, `offline`, `connecting`).
- **Main Area:** `max-w-[1600px]` centered container with comfortable padding.

### Mobile (`< 1024px`)
- **Bottom Tab Bar (replaces the mobile drawer for primary routes):** Fixed bottom bar (`bg-[var(--bg-panel)]`, `border-t border-[var(--border)]`, `min-h-[56px]`, `pb-safe`) with 5 thumb-friendly tabs (`>= 44×44px` tap targets):
  1. **Today** (`/`)
  2. **Fixtures** (`/fixtures`)
  3. **History** (`/history`)
  4. **Stats** (`/performance`)
  5. **Jobs** (`/automation`)
- **Compact Top Bar:** Shows app mark / current page title + system status badge (`ok` / `offline`) without wasting vertical space.
- **Main Content Bottom Padding:** Reserve bottom padding on `<main>` on mobile so content is never hidden behind the bottom tab bar.

> **Note vs. existing scaffold:** The older scaffold in [Sidebar.tsx](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/frontend/src/components/Sidebar.tsx) includes `Shortlist` and `Accumulator` links and uses a hamburger drawer on mobile. For Version one, align navigation to the 5 Version 1 routes above (move `Accumulator` to *Later*) and switch mobile navigation to the bottom tab bar.

---

## 4. Responsive Data Patterns

### Mobile (`< 768px`): Stacked Match & Prediction Cards
- Replace multi-column tables on narrow screens with vertical stacked cards (`rounded-xl border border-[var(--border)] bg-[var(--bg-panel)] p-4`).
- Each **Fixture Card** shows at most 4 quick-scan rows:
  1. Top row: Competition name + Kickoff time (`tabular-nums`) + Status badge (`Analysed`, `Skipped`, `Pending`).
  2. Matchup: Home team vs Away team (`15px–16px` semibold).
  3. Summary line: Model note or skip reason (e.g., `"Incomplete away stats — skipped"` — never `0`).
  4. Action cue: `"View analysis →"` tapping into `/fixtures/[id]`.
- Each **Prediction History Card** shows: Matchup + Kickoff, Market & Selection, `Model Prob %` vs `Original Odds (Bookmaker)` + `Locked timestamp`, and `Won / Lost / Void / Pending` badge.

### Desktop (`>= 768px`): Compact Tables
- Use `.table-wrap` and `<table>` with `12px` uppercase headers (`--text-muted`), `0.8rem 0.75rem` cell padding, and subtle row hover (`rgba(255, 255, 255, 0.02)`).

### Number & Label Formatting Rules
- **Probabilities:** `XX.X%` (e.g. `54.2%`) with `ProbabilityBar` where helpful.
- **Odds:** `X.XX` decimal format (e.g. `1.85`).
- **Expected Value:** Signed percentage (`+4.8%`, `-1.5%`).
- **Bookmaker Label:** Every bookmaker price must display its exact source tag (e.g. `API-Football / Bet365` or `Manual SportyBet`); never display another bookmaker's odds as SportyBet.
- **Money (when applicable later):** Stored in whole kobo, formatted with `₦` and commas (e.g. `₦3,000`).

---

## 5. Required Component & State Patterns

Reuse the existing component vocabulary in [ui.tsx](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/frontend/src/components/ui.tsx): `PageHeader`, `StatCard`, `Section`, `Card`, `Badge`, `ProbabilityBar`, `KeyValue`, `EmptyState`, `LoadingState`, `ErrorState`.

Every page must explicitly handle these 5 states:

1. **LoadingState:** Simple CSS spinner + plain label (e.g. `"Loading today's fixtures..."`) — no heavy JS shimmer dependencies.
2. **EmptyState:** Clear, honest message with zero fabricated picks:
   - On `/`: `"No qualifying selections today"` (when matches exist, but none pass quality gates) or `"No supported fixtures scheduled today"`.
   - On `/history` / `/performance`: `"No logged predictions yet"` / `"No settled predictions yet"`.
3. **ErrorState:** Plain-English explanation + `"Try again"` button (e.g. when backend is unreachable or free API rate limit was hit—never blank white screen).
4. **Skipped / Incomplete Data Banner:** Amber warning badge + explicit missing field(s) so missing stats are visibly distinguished from `0`.
5. **Pre-Kickoff Lock Indicator:** On `/history` and `/fixtures/[id]`, logged predictions display a lock timestamp (`Locked before kickoff at HH:MM`), `model_version`, and no edit/delete buttons for live predictions.

---

## 6. Page Wireframes (What Appears Above the Fold on Mobile)

- **`/login`:** Centered single card (`max-w-sm`), BoomPick mark, email/passcode sign-in, plain error banner on failure.
- **`/` (Today's Overview):** `PageHeader` (Today's date), 2×2 compact `StatCard` grid (`Analysed`, `Skipped`, `Qualifying Picks`, `Last Sync`), followed by **Qualifying Opportunities** list (or honest `EmptyState`).
- **`/fixtures`:** Date picker + competition filter bar (stacked cleanly, `>= 44px` height) → stacked Fixture Cards (mobile) / table (desktop).
- **`/fixtures/[id]`:** Match header (Teams, Competition, Kickoff, Status) → Data Quality notice (if any) → Form & Home/Away Goals (`KeyValue` pairs) → 4 Market Probability sections (`1X2`, `Double Chance`, `Over/Under Goals`, `Draw No Bet`) with `ProbabilityBar`, Fair Odds, and labelled Bookmaker Odds / EV.
- **`/history`:** Filter chips (`All`, `Pending`, `Won`, `Lost`, `Void` + Market select) → Pre-kickoff Prediction Cards/Table showing locked timestamp, model version, original odds, final score, and settled outcome.
- **`/performance`:** Low-sample warning banner (until minimum sample threshold is reached) → `StatCard` row (`Settled`, `Accuracy`, `ROI`, `Profit/Loss`, `Brier Score`) → Breakdown table/cards by Market (`1X2`, `Double Chance`, `O/U`, `DNB`). Keep charts optional or ultra-lightweight so mobile data stays small.
- **`/automation`:** Latest job status summary + run log list (`Job`, `Started`, `Fetched / Analysed / Skipped / Settled`, `Status`, `Error summary`) + manual `"Run sync now"` recovery button `(suggested)`.

---

## 7. Mobile & Slow-Data Guardrails

- **Touch targets:** Minimum `44×44px` height/width on all bottom tabs, filter buttons, form inputs, and retry buttons.
- **Zero secret keys in frontend:** Browser bundle only talks to authenticated backend API endpoints; provider keys and database service keys stay strictly server-side.
- **Graceful offline/slow feedback:** Show clear retry controls and preserve visible cached/loaded context if a secondary panel fails.
