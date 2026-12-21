# Football Intelligence Platform (BoomPick) — PRD

> **Version one** helps **the founder (a regular, data-conscious men's football bettor)** to **automatically research upcoming football fixtures, estimate market probabilities, compare odds value, and track every prediction's true performance over time**. It does **automated fixture and historical data collection, match form/goal analysis, Poisson-based probabilities across four markets (1X2, double chance, over/under goals, draw no bet), implied probability and expected value evaluation, immutable pre-kickoff prediction logging, automated result settlement, and a performance dashboard**. It doesn't do **the ~5.00 accumulator builder, confirmed SportyBet odds integration, machine learning enhancements, user accounts, paid subscriptions, notifications, or native mobile apps** yet. It works if **TBD — `(suggested)` daily fixtures are analysed automatically for 7 consecutive days with 100% of predictions locked before kickoff and zero manual spreadsheet research**.

---

## 1. Summary

This product is an automated web-based football intelligence platform that collects upcoming fixtures and historical team data, estimates statistical probabilities across key betting markets, compares those probabilities against available bookmaker odds, and logs every prediction before kickoff to measure real performance over time. It is built initially for the founder—a regular, data-conscious men's football bettor—with a long-term goal of validating whether the workflow serves other bettors as a subscription product. Its one core job in Version one is to replace manual multi-source match research with a single automated, transparent, and measurable research workflow.

---

## 2. Problem

### Who has it
Regular, data-conscious men's football bettors who rely on team statistics rather than gut feeling—starting with the founder.

> **Evidence status:** Customer discovery is incomplete. The initial product direction is based on the founder's personal betting research workflow and competitor research. Customer interviews are required to validate the problem, preferred features, existing alternatives and willingness to pay. No customer interview quotes exist yet.

### What they do today
- Manually collect upcoming football fixtures across leagues.
- Research team statistics, goals scored and conceded, home/away splits, and recent performance across different websites.
- Compare betting markets and bookmaker odds manually (primarily on SportyBet).
- Manually combine selections into daily accumulators targeting roughly 5.00 combined odds.
- Judge success from individual winning slips rather than tracking monthly ROI and calibration.

### Why that's painful
- Researching multiple fixtures and markets across separate sources takes too much time every day.
- Manual evaluation makes it hard to apply consistent statistical standards across matches.
- Without pre-kickoff logging and complete win/loss tracking, it is difficult to know whether selections have genuine value or only feel accurate after wins.

---

## 3. Competitors

This is not an empty market; several prediction and statistics platforms already exist.

| Competitor | What they offer | Potential gap for this product |
|---|---|---|
| **Forebet** | Free statistical football predictions, probabilities, and match info. | Build a more complete personal research and performance-tracking workflow. |
| **PredictZ** | Match predictions, score tips, and football statistics. | Show transparent probability estimates and preserve a complete prediction record. |
| **WinDrawWin** | Match predictions, form, and market statistics. | Combine analysis, odds evaluation, and independently measurable model performance. |
| **BetMines** | Prediction algorithms, betting filters, daily tips, and premium features (Nigerian App Store listing shows a ₦7,500/month premium option). | Focus on an explainable research engine and a transparent record of every prediction. |
| **FootyStats** | Football statistics and match research data with paid premium features. | Turn research directly into automated probability estimates, opportunity evaluation, and performance tracking. |

### Why someone would switch
The product must **not** compete by claiming higher prediction accuracy before evidence exists. Its proposed differentiation is combining the full workflow in one place with an independently inspectable record:
1. **Automated research:** collect fixtures and analyse supported matches automatically.
2. **Probability-first analysis:** show estimated probabilities rather than bare "who will win" tips.
3. **Odds evaluation:** compare estimated probabilities against actual bookmaker prices where available.
4. **Transparent tracking:** record every prediction before kickoff—including losses—with original odds and model version.
5. **Personal accumulator workflow (later):** build accumulators around ~5.00 combined odds with probability and correlation checks.
6. **SportyBet relevance (if permitted):** prioritise SportyBet odds when a reliable, authorised source becomes available.

> **Competitive warning:** None of these features are unique individually; the advantage depends on executing the end-to-end workflow better. Hands-on competitor testing and user interviews are still needed to confirm where existing tools fall short.

---

## 4. Users and roles

### Version one (personal use)
- **Founder (Personal User):**
  - **Can:** view upcoming fixtures, match analyses, estimated probabilities, odds evaluations, prediction history, and performance metrics; inspect why fixtures were skipped; review scheduled job runs `(suggested: and trigger a manual sync/check run)`.
  - **Can't:** generate predictions after kickoff, silently alter locked pre-kickoff predictions, delete historical losses `(suggested)`, or treat missing statistics as zero.

### Commercial release (Next versions — `TBD`)
- **Subscriber / Paid Bettor (`TBD`):**
  - **Can:** view supported competitions, match analyses, probabilities, odds evaluations, prediction track record, and personal saved preferences/accumulators (`TBD` by tier).
  - **Can't:** view other users' private data or bets, alter model predictions, or access paid tiers without a verified active subscription.
- **Admin / Operator (`TBD`):**
  - **Can:** manage supported competitions, model versions, data providers, and system health.
  - **Can't:** silently alter historical predictions or hide losses from the public track record.

---

## 5. Version one

### Must-haves (Version one)
1. **Fixture collection** — *Why:* the workflow cannot run automatically unless upcoming men's football fixtures (prioritising major European competitions) are pulled without duplicates.
2. **Historical data** — *Why:* Poisson probability estimates depend on stored historical results, team performance, and supported statistics.
3. **Match analysis** — *Why:* users need transparent inputs—recent form, goals scored/conceded, home/away performance, and team strength—to understand why a probability looks the way it does.
4. **Prediction engine** — *Why:* generating statistical probabilities via a Poisson-based model and team-strength measures replaces manual guesswork.
5. **Betting markets (initial four)** — *Why:* supporting 1X2, double chance, over/under goals, and draw no bet covers the core markets needed before expanding to niche markets.
6. **Opportunity evaluation** — *Why:* calculating implied probability, fair odds, and estimated expected value (when reliable bookmaker odds exist) separates attractive odds from genuine value.
7. **Prediction history** — *Why:* saving predictions, timestamps, original odds, and model versions before kickoff creates an auditable record that builds trust.
8. **Results tracking** — *Why:* automatically retrieving completed match scores and settling eligible predictions removes manual tracking bias.
9. **Performance dashboard** — *Why:* displaying accuracy, ROI, profit/loss, Brier score, and performance by market proves whether the methodology works over time.
10. **Automation** — *Why:* scheduling fixture collection, data updates, prediction generation, and result settlement eliminates daily manual chores.

> *(Suggested note: Ten must-haves is ambitious for a small first build; if timeline pressure requires cutting scope further, consider deferring advanced dashboard breakdowns like Brier score or automated scheduling triggers to Phase 7/later while keeping pre-kickoff logging intact.)*

### Non-negotiable rules & what Version one must NOT promise
- **Must NOT promise:** guaranteed wins or consistent profits; a guaranteed daily 5.00 accumulator; a 60–80% win rate without evidence; complete worldwide coverage at launch; confirmed SportyBet integration before a permitted source exists; proven superiority over competitors; or validated customer demand/willingness to pay.
- **Technical & integrity rules:**
  - No duplicate fixtures.
  - No predictions generated after kickoff.
  - No silently changing historical predictions.
  - No treating missing statistics as zero.
  - No presenting odds from another bookmaker as SportyBet odds.
  - No forced daily selections (returning zero qualifying selections is a valid outcome).
  - No claiming high probability automatically means positive expected value.
  - Preserve losses alongside wins.
  - Separate individual prediction performance from accumulator performance.

### Next versions (Not in Version one)
- **Accumulator builder targeting ~5.00 combined odds** *(Next)* — waits so Version one validates individual match probabilities and selection quality without forcing daily slips.
- **Improved odds comparison & SportyBet integration** *(Next)* — waits until a reliable, permitted SportyBet odds source is confirmed.
- **Machine learning enhancements** *(Next)* — waits until the statistical baseline is validated and ML proves measurable improvement over it.
- **More competitions & deeper statistics** *(Next)* — waits until free API capacity and data reliability are proven on major leagues first.
- **Advanced markets (BTTS, team totals, handicaps)** *(Later)* — waits until the initial four markets are calibrated and tracked.
- **User accounts & saved preferences** *(Commercial release)* — waits until personal workflow value is proven.
- **Subscription & payment infrastructure** *(Commercial release)* — waits until willingness to pay and pricing are validated through user interviews.
- **User-facing reports & notifications** *(Later)* — waits for multi-user commercial accounts.
- **Mobile application** *(Later)* — waits until web validation succeeds.

---

## 6. User stories

1. **Fixture collection**
   - *As the founder, I want upcoming men's football fixtures retrieved automatically without duplicates so that I never have to gather match schedules manually.*
   - **Done when:** I open the Fixtures page for today or tomorrow and see upcoming matches for the configured competitions listed once each with kickoff times, or a clear message if no fixtures are scheduled.

2. **Historical data**
   - *As the founder, I want historical results and team statistics collected and stored automatically so that predictions always rest on real past matches.*
   - **Done when:** Each upcoming fixture shows how many historical matches/stats were loaded for both teams, and any team with missing data is flagged as incomplete rather than filled with zeros.

3. **Match analysis**
   - *As the founder, I want each match analysed for recent form, goals scored/conceded, home/away splits, and team strength so that I can verify the reasoning behind every number.*
   - **Done when:** Opening any analysed fixture displays both teams' recent form, home/away goal averages, and team-strength summary alongside any data-quality warnings.

4. **Prediction engine**
   - *As the founder, I want a Poisson-based model to calculate outcome probabilities so that match forecasts are systematic rather than intuitive.*
   - **Done when:** Every analysed fixture displays estimated probabilities (%) and the model version used, and fixtures missing required data are skipped with a clear reason.

5. **Betting markets**
   - *As the founder, I want probabilities calculated for 1X2, double chance, over/under goals, and draw no bet so that I can assess multiple markets per match.*
   - **Done when:** On a match detail view, I can inspect probabilities across all four supported markets without needing external calculators.

6. **Opportunity evaluation**
   - *As the founder, I want implied probability, fair odds, and estimated expected value calculated whenever reliable bookmaker odds are available so that I can spot genuine value.*
   - **Done when:** When odds are available, each market option shows bookmaker odds (with the bookmaker's name), implied probability, fair odds, and estimated EV; when no selections pass quality checks, the app explicitly displays "no qualifying selections" instead of forcing picks.

7. **Prediction history**
   - *As the founder, I want every prediction, timestamp, original odds, and model version saved before kickoff so that my track record is honest and auditable.*
   - **Done when:** Opening Prediction History shows predictions locked with a timestamp earlier than kickoff, original odds, and model version, and matches that have already kicked off cannot receive new predictions.

8. **Results tracking**
   - *As the founder, I want completed match results retrieved and predictions settled automatically so that I don't have to manually grade wins and losses.*
   - **Done when:** After a match finishes, its final score appears in Prediction History and every pre-kickoff prediction for that match is marked won, lost, or void—with losses preserved alongside wins.

9. **Performance dashboard**
   - *As the founder, I want a dashboard showing accuracy, ROI, profit/loss, Brier score, and market breakdowns so that I can judge whether the model works over a meaningful sample.*
   - **Done when:** Opening the Performance page shows updated totals across all settled predictions (never excluding losses), broken down by market, plus sample-size counts.

10. **Automation**
    - *As the founder, I want fixture collection, data updates, prediction generation, and result settlement to run on a schedule so that my daily research is ready when I open the app.*
    - **Done when:** Opening the Automation status page shows recent scheduled runs with timestamps, counts (fetched, analysed, skipped, settled), and any errors without me running manual scripts.

---

## 7. Rules and edge cases

- **Missing data:** Missing team statistics must **never** be treated as `0`. Skip prediction generation for that fixture (or mark affected markets unavailable) and display the exact missing-data reason.
- **Kickoff cutoff:** No prediction may be created or modified once a match's kickoff time has passed.
- **Duplicate fixtures:** Re-running fixture collection must update fixture status/kickoff if changed, never create a duplicate match record.
- **Immutability & deletion:**
  - Pre-kickoff prediction snapshots (probabilities, original odds, model version, timestamp) must **never** be silently altered after creation.
  - `(Suggested)` Logged predictions and losses cannot be deleted by users so the track record stays honest; only clearly marked pre-release/sandbox test runs `(suggested)` may be purged before real tracking starts (`TBD`).
- **Bookmaker labelling & EV honesty:** Odds from another bookmaker must never be labelled as SportyBet odds. High probability must never be labelled positive EV unless model probability exceeds implied bookmaker probability.
- **No forced picks:** If zero selections meet criteria on a given day, return an empty/no-selection state with explanation.
- **API rate limit or provider outage:** `TBD` — `(suggested)` stop fetching gracefully once free API quota is reached, keep already-saved predictions intact, log which fixtures were deferred/skipped, and retry on the next scheduled window.
- **Separate performance tracking (when accumulators arrive later):** Individual prediction performance must always be reported separately from accumulator performance.
- **Payments failing / cancelling / refunds (Commercial release — Later, `TBD`):** Not applicable in Version one (free personal use). For future commercial release (`TBD`): `(suggested)` paid access must only unlock after server-side payment confirmation; failed or abandoned checkouts grant no access; cancelling stops future renewals while keeping access until the current billing period ends and preserving user history.

---

## 8. Money

- **Version one:** **Free** for personal use while testing research efficiency and statistical usefulness.
- **Commercial pricing hypotheses (NOT validated, NOT decided):**
  - *Basic (proposed):* `₦3,000–₦5,000/month` — match analysis, probabilities, and prediction history.
  - *Advanced (proposed):* `₦7,000–₦12,000/month` — more competitions, advanced filters, odds evaluation, and accumulator tools.
  - *Competitor reference:* BetMines lists `₦7,500/month` for premium access in its Nigerian App Store listing.
- **How and when users pay (Commercial release):** `TBD` (whether to offer a free tier, single plan vs tiered plans, billing provider, and willingness to pay among Nigerian bettors are all open).
- **Running costs:** Initial budget is **free data sources, free APIs, and zero-cost/low-cost hosting** (`TBD` which free API and hosting combination can reliably run scheduled jobs without exceeding free limits).

---

## 9. Integrations

| Integration | Version one | Commercial / Later (`TBD`) | Purpose |
|---|---|---|---|
| **Football data API** | Required (`TBD` which free provider) | Expanded paid provider if validated (`TBD`) | Upcoming fixtures, historical match results, team statistics, completed scores. |
| **Bookmaker odds source** | Optional / `TBD` (only if reliable & permitted) | SportyBet odds integration if a permitted source exists (`TBD`) | Retrieve real market odds to evaluate implied probability and EV. |
| **Payments** | None (v1 is free) | `TBD` (e.g., Paystack `(suggested)` for Naira subscriptions) | Collect and verify monthly subscriptions. |
| **Email** | None | `TBD` | Account sign-in/recovery, receipts, and optional reports. |
| **WhatsApp** | None | `TBD` | Optional user-facing match alerts or daily summaries if validated. |
| **AI / Machine Learning** | None (Poisson statistical baseline only) | ML enhancements (`Next`) only after outperforming statistical baseline | Improve probability calibration once sufficient settled evidence exists. |

---

## 10. The basics

- **Mobile & slow-data friendliness:** Must work cleanly on a cheap Android phone over slow mobile data—readable text/tables on small screens, minimal data transfer, no heavy charts blocking basic match lists `(suggested)`.
- **Security of keys:** No API keys, database service keys, or future payment secret keys may ever be placed in frontend code or sent to the browser.
- **Data isolation:** In Version one, only the founder can access the workspace `(suggested: behind a private login)`. When multi-user accounts launch later, each user must only see their own saved data and preferences, enforced at the database access layer.
- **Honest communication:** Probabilities are clearly presented as statistical estimates, never guarantees.

---

## 11. Success

- **Version one evaluation check:** `TBD` — `(suggested)` after **7 consecutive days** (and then **1 full month**) of personal use:
  1. Scheduled runs complete automatically on at least **5 of 7 days** `(suggested)` without manual intervention.
  2. Founder uses the app instead of manual multi-site spreadsheet research, reducing daily match-research time to **under 15 minutes** `(suggested)`.
  3. **100%** of logged predictions have pre-kickoff timestamps, original odds (when available), and model version recorded, with **100%** of completed matches settled automatically.
  4. Accumulate at least **100 settled predictions** `(suggested — minimum sample size is TBD)` to honestly review calibration (Brier score) and ROI before making any commercial or pricing decisions.

---

## 12. Open questions and assumptions

### Assumptions made while writing
- `(Suggested)` Existing files in this repository ([BoomPick_prd.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/BoomPick_prd.md) and scaffolded code) are treated as prior context, not locked constraints—whether to replace `BoomPick_prd.md` and build atop the existing scaffold is still `TBD`.
- `(Suggested)` Version one includes a private login gate for the founder if hosted on the public internet, even though multi-user registration waits for commercial release.
- `(Suggested)` Users cannot delete logged predictions once saved before kickoff; only flagged sandbox/test records can be cleared.
- `(Suggested)` Week-1 / month-1 numerical success targets (5 of 7 days, <15 minutes, 100+ predictions) are placeholders until confirmed by the founder.

### Open questions (from research summary & interview)

**Existing project & scope**
1. Should `docs/PRD.md` officially replace [BoomPick_prd.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/BoomPick_prd.md), and should [docs/BUILD-PLAN.md](file:///c:/Users/thegl/OneDrive/Documents/BoomPick/docs/BUILD-PLAN.md) build on the existing scaffold (`frontend/`, `backend/`, `supabase/`) or start fresh? — *blocks: Build Plan Phase 1*
2. What exact Version 1 success number (e.g., days used, minutes saved, sample size) defines "working" for you? — *blocks: Phase 8 validation*
3. Can test predictions be deleted/cleared before real tracking starts, while real pre-kickoff predictions remain permanent? — *blocks: Phase 2 & Phase 6*

**Product & customer validation**
4. Do other data-conscious bettors experience the same research problem? — *blocks: Commercial release*
5. Do target bettors want individual betting opportunities, ready-made accumulators, or both? — *blocks: Next versions (Accumulator builder)*
6. Do target bettors trust model-generated probabilities more than conventional tips? — *blocks: Commercial release*
7. Which existing platforms do target bettors currently use, and what would make them switch? — *blocks: Commercial release*
8. Would target bettors (including Nigerian bettors) pay ₦3,000–₦5,000 or ₦7,000–₦12,000 monthly? — *blocks: Commercial release*

**Data & technical feasibility**
9. Which exact competitions/leagues should be supported on day one? — *blocks: Phase 3*
10. Which free API provides enough historical data and competition coverage? — *blocks: Phase 3*
11. Can reliable xG and advanced stats be obtained without paying? — *blocks: Phase 4 (or Next versions)*
12. Can SportyBet odds be retrieved through a reliable, permitted source—and if not, should v1 allow manual SportyBet odds entry, show another bookmaker's odds clearly labelled, or show fair odds only? — *blocks: Phase 5*
13. What is the realistic number of fixtures analysable within free API rate limits, and what happens when limits are hit? — *blocks: Phase 3 & Phase 7*
14. Which hosting option can run scheduled jobs reliably at zero/minimal cost? — *blocks: Phase 1 & Phase 7*

**Prediction quality**
15. How much historical data is needed per team before trusting/generating Poisson estimates? — *blocks: Phase 4*
16. What probability calibration standard (e.g. target Brier score) should the product meet? — *blocks: Phase 8*
17. What minimum sample size is required before evaluating profitability/ROI? — *blocks: Phase 8*
18. How should correlation between selections in the same accumulator be handled? — *blocks: Next versions (Accumulator builder)*
19. What exact thresholds qualify a betting opportunity worth displaying (minimum probability, EV, or confidence)? — *blocks: Phase 5*

**Commercial model & integrations**
20. Should the commercial product offer a free tier? — *blocks: Commercial release*
21. Should pricing be one monthly plan or multiple tiers (e.g. gated by competitions, filters, odds comparison, or accumulators)? — *blocks: Commercial release*
22. What customer acquisition channel is realistic for a new product? — *blocks: Commercial release*
23. Which payment provider (e.g., Paystack), email/WhatsApp tool, and failure/cancellation rules will be used at commercial launch? — *blocks: Commercial release*
