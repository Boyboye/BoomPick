# Build plan — Football Intelligence Platform (BoomPick)

Based on [PRD.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/docs/PRD.md) and [UI-FOUNDATION.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/docs/UI-FOUNDATION.md). Tick phases off as they're done.

> **Note:** Because several decisions in [PRD.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/docs/PRD.md) are still marked `TBD` (such as whether to build on top of the existing scaffold in `frontend/`, `backend/`, and `supabase/` or start fresh, which day-one leagues and free data API to use, and how to handle missing SportyBet odds), unconfirmed details in this plan are marked `(suggested)` or `TBD`.

## How we work
- One phase at a time. Don't start the next phase until I say so.
- At the end of each phase: run the app, tell me what to check, and stop.
- Commit after each phase passes.

---

## 1. User flows

### Flow 1: Founder opens the app & views today's overview (Private access)
1. Founder opens the web app on phone or desktop.
2. If not signed in `(suggested)`, app redirects to `/login`.
3. Founder signs in and lands on `/` (Today's Overview).
4. Sees today's date, latest automation run status, count of analysed fixtures, and qualifying opportunities (if any).
- **If no fixtures are scheduled today:** show `"No supported fixtures scheduled today."`
- **If sign-in fails:** show a plain error and keep all match/prediction data hidden.

### Flow 2: Automated fixture collection & viewing fixtures
1. Scheduled job (or manual trigger on `/automation`) fetches upcoming men's football fixtures for supported competitions.
2. System checks for existing fixtures so duplicates are never created; updated kickoff times update the existing match.
3. Founder opens `/fixtures` and filters by date or competition.
4. Sees each match with teams, competition, kickoff time, and status (`Analysed`, `Skipped`, or `Pending`).
- **If a fixture already exists:** update its status/kickoff without creating a duplicate row.
- **If the data provider limit is hit or unreachable:** stop gracefully, keep existing fixtures intact, log the error on `/automation`, and show a notice banner `"Fixture sync incomplete — provider limit or connection issue."`

### Flow 3: Historical data & match analysis
1. For each upcoming fixture, system collects recent results, goals scored/conceded, home/away splits, and team strength inputs.
2. Founder taps a fixture on `/fixtures` to open `/fixtures/[id]`.
3. Sees recent form, home/away scoring and conceding averages, team strength, and data-quality notes.
- **If required team stats are missing:** **never** fill missing stats with `0`; mark the fixture `Skipped — insufficient historical data` and show which stats are missing.

### Flow 4: Poisson probability & betting market inspection
1. For eligible fixtures, the prediction engine runs the Poisson-based model (`model_version`) and calculates probabilities for 1X2, double chance, over/under goals, and draw no bet.
2. Founder opens `/fixtures/[id]` and views probabilities (%) across all four markets alongside the model version.
- **If a match has already kicked off:** block new probability/prediction generation for live/started matches and show `"Kickoff passed — prediction locked or unavailable."`

### Flow 5: Odds evaluation & spotting opportunities
1. When reliable bookmaker odds are available, system calculates implied probability, fair odds, and estimated expected value (EV) for each supported market outcome.
2. System labels every odds figure with the exact bookmaker name (never calling another bookmaker's odds "SportyBet").
3. Founder views `/` or `/fixtures/[id]` to inspect qualifying opportunities (where EV/probability pass configured gates).
- **If SportyBet odds are unavailable (`TBD`):** either show model probabilities & fair odds only, show another labelled bookmaker's odds, or allow manual odds entry on `/fixtures/[id]` (`TBD` in PRD Open Questions).
- **If zero opportunities qualify today:** show `"No qualifying selections today"` with reasons—never force picks.

### Flow 6: Pre-kickoff prediction logging
1. Before kickoff, the system saves a locked snapshot of eligible predictions: fixture, market, selection, model probability, model version, original odds (if available), bookmaker source, and timestamp.
2. Founder opens `/history` and filters by status (`Pending`, `Won`, `Lost`, `Void`) or market.
3. Sees every prediction with its pre-kickoff timestamp, original odds, and model version.
- **If anyone tries to edit or delete a logged pre-kickoff prediction:** block the change so historical predictions and losses are never silently altered. *(Exception: flagged pre-release sandbox/test data if allowed — `TBD`.)*

### Flow 7: Automated result tracking & settlement
1. Scheduled job checks completed fixtures after full-time and retrieves official final scores.
2. System settles each eligible pre-kickoff prediction as `Won`, `Lost`, or `Void` based on the final score and market rules, preserving all losses.
3. Founder opens `/history` and sees updated final scores and settled outcomes.
- **If a match is postponed or abandoned:** mark affected predictions `Void` (or `Postponed` until rescheduled) rather than `Won`/`Lost`.
- **If final score is not yet available:** keep prediction `Pending` and retry on the next settlement run.

### Flow 8: Performance dashboard review
1. Founder opens `/performance`.
2. Sees settled prediction count, accuracy (%), ROI (%), profit/loss, calibration metric (Brier score), and a breakdown by each of the four markets (1X2, double chance, over/under, draw no bet).
- **If fewer than minimum sample size are settled (or zero settled yet):** show empty state `"No settled predictions yet"` or a clear low-sample warning so small streaks aren't mistaken for proof.

### Flow 9: Automation monitoring
1. Scheduled jobs run fixture collection, data/odds refresh, pre-kickoff prediction generation, and result settlement automatically.
2. Founder opens `/automation` to view recent run history: job type, start/end time, counts (`fetched`, `analysed`, `skipped`, `settled`), and status (`Success`, `Partial`, `Failed`).
- **If a scheduled run fails:** show the plain-English error and affected step on `/automation` `(suggested: plus a "Run sync now" button for manual recovery)`.

---

## 2. Pages

- `/login` — `(suggested)` Private sign-in so only the founder can access the personal tool.
- `/` — Today's Overview: date, latest automation status, today's fixture summary, and qualifying opportunities (or "No qualifying selections").
- `/fixtures` — Fixtures list: upcoming matches by date and competition, analysis status (`Analysed` / `Skipped` + reason).
- `/fixtures/[id]` — Match Detail: historical form, home/away stats, data quality, Poisson probabilities for all 4 markets, fair odds vs labelled bookmaker odds & EV.
- `/history` — Prediction History: immutable pre-kickoff predictions, timestamps, original odds, model versions, final scores, and settled outcomes (wins and losses).
- `/performance` — Performance Dashboard: overall accuracy, ROI, profit/loss, Brier score, sample size, and breakdown by market.
- `/automation` — Automation & Data Runs: schedule status, run logs (fetched/analysed/skipped/settled), and error messages.

---

## 3. Data plan (plain English, no SQL yet)

### competitions
- **Holds:** competition name, country/region, external provider ID, enabled flag (yes/no), priority order.
- **Required:** name, external provider ID, enabled flag.
- **Who can see/change:** Founder can view `(suggested: and toggle enabled)`; automated sync reads/updates.
- **When deleted:** Cannot delete if linked fixtures exist; disable instead so history stays intact.

### teams
- **Holds:** team name, external provider ID, home competition.
- **Required:** team name, external provider ID.
- **Who can see/change:** Founder can view; automated sync creates/updates.
- **When deleted:** Never deleted while fixtures or historical results reference the team.

### fixtures
- **Holds:** external provider ID (unique), competition, home team, away team, kickoff date/time, match status (`scheduled`, `live`, `finished`, `postponed`, `cancelled`), final home score, final away score, last synced time.
- **Required:** external provider ID, competition, home team, away team, kickoff date/time, match status.
- **Who can see/change:** Founder can view; automated sync creates/updates.
- **When deleted:** Not deleted once predictions exist; postponed/cancelled matches update status.

### team_match_history (historical results & stats)
- **Holds:** team, match date, opponent, home/away flag, goals scored, goals conceded, competition, data completeness status. Missing stats are stored as **unknown/missing**, never `0`.
- **Required:** team, match date, home/away flag, goals scored, goals conceded.
- **Who can see/change:** Founder can view summaries; automated sync writes.
- **When deleted:** Retained for model calculation and auditability.

### match_analyses
- **Holds:** fixture, recent form summary, home/away goal averages, team-strength ratings, Poisson goal expectancies, market probabilities (1X2, double chance, over/under goals, draw no bet), model version, data-quality status (`complete`, `incomplete`, `skipped`), skip reason (if skipped), created/updated timestamp.
- **Required:** fixture, model version, data-quality status.
- **Who can see/change:** Founder can view; analysis engine writes before kickoff.
- **When deleted:** Replaced or versioned before kickoff only; never deleted after kickoff if tied to a prediction.

### bookmaker_odds
- **Holds:** fixture, bookmaker name (explicitly labelled; never mislabelled as SportyBet), market, selection, decimal odds, implied probability, captured timestamp.
- **Required:** fixture, bookmaker name, market, selection, decimal odds, captured timestamp.
- **Who can see/change:** Founder can view `(suggested: or enter manual SportyBet odds if enabled)`; odds sync writes.
- **When deleted:** Historical odds snapshots tied to logged predictions cannot be deleted.

### predictions (immutable pre-kickoff record)
- **Holds:** fixture, market, selection, model probability, fair odds, original bookmaker odds (optional if odds unavailable), bookmaker name, estimated EV, model version, locked-before-kickoff timestamp, settlement status (`pending`, `won`, `lost`, `void`), unit stake or stake amount, profit/loss, settled timestamp, sandbox/test flag `(suggested)`.
- **Required:** fixture, market, selection, model probability, model version, locked-before-kickoff timestamp, settlement status.
- **Money rule:** If any stake, profit/loss, or future commercial currency amounts are stored in real money (Naira), store **money in kobo as whole numbers** (for example, `₦100 = 10000`, `₦3,000 = 300000`), never as decimals. Unit-stake tracking (`1.00 unit`) is separate from currency amounts.
- **Who can see/change:** Founder can view all records; backend service creates **only before kickoff** and updates **only settlement fields** (`settlement status`, `profit/loss`, `settled timestamp`) once the match finishes. Original probability, odds, model version, and timestamp cannot be edited.
- **When deleted:** Cannot be deleted once logged in live mode (losses must be preserved alongside wins). `(Suggested)` Only records flagged as pre-release sandbox/test runs may be cleared before real tracking begins (`TBD`).

### automation_runs
- **Holds:** job type (`fixtures`, `history`, `analysis`, `settlement`), started time, finished time, status (`running`, `success`, `partial`, `failed`), counts (`fetched`, `analysed`, `skipped`, `settled`), error/skip summary.
- **Required:** job type, started time, status.
- **Who can see/change:** Founder can view; scheduler/backend writes.
- **When deleted:** Old logs may be pruned after `TBD` days without affecting predictions.

### Future commercial tables (NOT in Version one — `TBD`)
- **users & subscriptions (Commercial release only):** user account, subscription tier, status, billing period end, payment amount **in kobo as whole numbers** (`TBD`: e.g., `₦3,000 = 300000 kobo`), payment reference.
- **Who can see what:** Each subscriber can only see and edit their own saved preferences/tracked bets; nobody can see another user's private data.

### Who can see what (Version one)
- All data in Version one belongs to the **founder's private workspace**.
- Signed-out visitors cannot view fixtures, predictions, or analytics (redirected to `/login`, `(suggested)`).
- Secret API keys and database admin credentials live strictly on the server—never in the browser/frontend.

---

## 4. Phases

### Phase 1 — Skeleton & Private Access
**Goal:** The app runs locally and on a live URL, works on a phone screen, and keeps unauthenticated visitors out.
**Build:**
- [ ] Confirm whether to build atop the existing repo scaffold or start clean (`TBD` in Open Questions).
- [ ] App shell following [UI-FOUNDATION.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/docs/UI-FOUNDATION.md): dark slate + green theme, left sidebar on desktop, bottom tab bar on mobile linking `/`, `/fixtures`, `/history`, `/performance`, `/automation`.
- [ ] Private founder login at `/login` `(suggested)` so signed-out visitors cannot access app pages.
- [ ] Environment setup ensuring no secret keys exist in frontend code.
**Check:** Open the live URL on your Android phone, verify `/fixtures` redirects to `/login` when signed out, sign in, and tap every bottom navigation tab without errors or horizontal scrolling.

### Phase 2 — Database & Integrity Rules
**Goal:** Storage tables and security/immutability rules are live early so duplicates, post-kickoff edits, and leaked secrets are impossible.
**Build:**
- [ ] Create storage for `competitions`, `teams`, `fixtures`, `team_match_history`, `match_analyses`, `bookmaker_odds`, `predictions`, and `automation_runs`.
- [ ] Enforce uniqueness on external fixture IDs (no duplicate fixtures).
- [ ] Enforce access rules (owner-only read; server-only writes; no secret keys in frontend).
- [ ] Enforce pre-kickoff lock and immutability rules on `predictions` (reject predictions after kickoff; block editing locked odds/probabilities/timestamps; block deleting live predictions).
- [ ] Seed sample test data `(suggested: flagged as test data)`.
**Check:** Open `/fixtures` and `/history` to see the seeded sample fixture and prediction; confirm signed-out browsers see nothing, and confirm the UI gives a clear refusal if you try to log a prediction on a started match or edit/delete a locked prediction.

### Phase 3 — Fixture & Historical Data Collection
**Goal:** Real upcoming fixtures and past team match results are fetched and stored automatically with honest missing-data handling.
**Build:**
- [ ] Connect chosen free football data provider (`TBD` which API).
- [ ] Sync upcoming men's football fixtures for day-one competitions (`TBD` which leagues) without creating duplicates.
- [ ] Sync historical match results and supported team stats, keeping missing values as missing (never `0`).
- [ ] Handle provider rate limits/outages gracefully and log counts on `/automation`.
- [ ] Display upcoming fixtures and `Complete` / `Incomplete` data status on `/fixtures`.
**Check:** Open `/fixtures` for today/tomorrow and see real upcoming matches with zero duplicates; open a match with incomplete stats and see a clear missing-data flag instead of `0`.

### Phase 4 — Match Analysis & Poisson Prediction Engine
**Goal:** Every eligible fixture gets transparent form/goal analysis and Poisson probabilities across all four v1 markets.
**Build:**
- [ ] Calculate recent form, goals scored/conceded, home/away splits, and team strength from stored history.
- [ ] Skip matches missing required historical data and record the skip reason.
- [ ] Run Poisson model (`poisson-v1`) to generate probabilities for **1X2**, **double chance**, **over/under goals**, and **draw no bet**.
- [ ] Display full match analysis, probabilities, model version, and data-quality warnings on `/fixtures/[id]`.
**Check:** Open any analysed match on `/fixtures/[id]` and see recent form, home/away averages, and probabilities (%) for all four markets; open a skipped match and see the plain-English skip reason.

### Phase 5 — Odds & Opportunity Evaluation
**Goal:** Compare model probabilities against available bookmaker odds honestly, without ever forcing daily picks.
**Build:**
- [ ] Ingest/store available bookmaker odds with explicit bookmaker name and timestamp (never mislabelled as SportyBet).
- [ ] Calculate implied probability, fair odds, and estimated expected value (EV).
- [ ] Apply quality thresholds (`TBD`) to rank qualifying opportunities without forcing selections.
- [ ] Display opportunities on `/` and odds comparison on `/fixtures/[id]`, including the `"No qualifying selections today"` state.
**Check:** Open `/` and `/fixtures/[id]` to inspect fair odds vs clearly labelled bookmaker odds and EV; test a day/filter with no qualifying picks and confirm the app shows `"No qualifying selections today"` instead of weak tips.

### Phase 6 — Pre-Kickoff Prediction Logging & Result Settlement
**Goal:** Every prediction is locked before kickoff and automatically settled as won, lost, or void after full-time.
**Build:**
- [ ] Automatically save pre-kickoff prediction snapshots (probabilities, original odds, model version, timestamp).
- [ ] Automatically retrieve completed match results and settle eligible predictions (`won`, `lost`, `void`), preserving every loss.
- [ ] Build `/history` with filters by status and market, showing original snapshot vs final score.
**Check:** Open `/history` before kickoff to see locked predictions with pre-kickoff timestamps; verify started matches cannot be predicted; after matches finish, reopen `/history` and confirm results settled automatically with both wins and losses visible.

### Phase 7 — Performance Dashboard & Scheduled Automation
**Goal:** Measure honest long-term performance and run the whole daily pipeline on a schedule without manual effort.
**Build:**
- [ ] Calculate accuracy, ROI, profit/loss, Brier score, sample size, and breakdown by market on `/performance`.
- [ ] Schedule automated runs for fixture collection, data updates, pre-kickoff predictions, and result settlement.
- [ ] Build `/automation` showing run history, counts, errors, and a manual recovery trigger `(suggested)`.
**Check:** Open `/performance` to see real metrics across settled predictions; leave the app alone overnight, open `/automation` the next morning, and confirm fixtures, predictions, and settled results updated automatically.

### Phase 8 — Slow-Data Polish & 7-Day Personal Check
**Goal:** Confirm the app is reliable on a cheap Android phone over slow mobile data and passes a real 7-day personal test.
**Build:**
- [ ] Polish loading, empty, error, and API-limit states across all pages.
- [ ] Check mobile layout, tap targets, and page weight on a cheap Android phone / throttled connection.
- [ ] Clear any flagged sandbox/test records `(suggested)` and start clean live tracking.
**Check:** Use the app on a phone over mobile data for 7 consecutive days `(suggested)` with zero manual spreadsheet research and verify 100% of predictions are logged before kickoff and settled automatically.

---

## Later (not in this plan)
- **~5.00 Accumulator builder** (with probability and correlation rules; kept separate from individual prediction performance).
- **SportyBet live odds integration** (once a reliable, permitted source is confirmed).
- **Machine learning enhancements** (only after proving improvement over the Poisson baseline).
- **More competitions & deeper stats** (such as xG if affordable/reliable).
- **Advanced markets** (BTTS, team totals, handicaps).
- **User accounts & saved preferences** (commercial release).
- **Subscriptions & payments** (commercial release — e.g., Paystack, whole-number kobo pricing, failed-payment and cancellation rules).
- **User-facing reports & notifications** (Email / WhatsApp).
- **Native mobile app**.

---

## Open questions blocking phases
- **Blocks Phase 1:** Replace [BoomPick_prd.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/BoomPick_prd.md) and build on existing `frontend/` + `backend/` + `supabase/` scaffold, or start fresh? Free hosting choice for scheduled jobs?
- **Blocks Phase 2 & 6:** Can flagged pre-release test predictions be cleared before live tracking starts?
- **Blocks Phase 3:** Which exact competitions/leagues on day one? Which free football API? Free API daily fixture limit & rate-limit handling?
- **Blocks Phase 4:** Minimum historical matches needed before trusting Poisson estimates? Whether free xG is available or deferred?
- **Blocks Phase 5:** Fallback when SportyBet odds aren't available (fair odds only, other labelled bookmaker, or manual input)? Minimum thresholds for a qualifying opportunity?
- **Blocks Phase 8:** Exact week-1 / month-1 success numbers, target Brier score, and minimum sample size before evaluating ROI?
- **Blocks Commercial Release (Later):** All customer validation, free-tier, pricing-tier, payment-provider, and email/WhatsApp questions.
