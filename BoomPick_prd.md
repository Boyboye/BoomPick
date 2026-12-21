# product requirements document (prd)

## project: daily 5.00 football prediction system

**version:** 1.0\
**product type:** personal football analytics and betting prediction
application\
**initial platform:** web application\
**primary objective:** identify, evaluate and combine football betting
selections targeting approximately 5.00 decimal odds\
**initial users:** personal use\
**future direction:** subscription-based football prediction platform

------------------------------------------------------------------------

# 1. product overview

## 1.1 product description

the daily 5.00 football prediction system is a data-driven football
analytics application designed to analyse scheduled football fixtures,
evaluate individual betting markets, estimate outcome probabilities and
construct carefully selected accumulators targeting approximately 5.00
combined decimal odds.

the system will use historical match data, team performance, league
statistics, home and away records, head-to-head records, expected goals
where available, team news and bookmaker odds to evaluate potential
selections.

rather than selecting a fixed number of matches, the application will
determine how many selections are necessary to reach the target odds
while maintaining acceptable statistical quality.

the application must be able to recommend no accumulator when the
available opportunities do not satisfy its selection criteria.

## 1.2 problem statement

traditional accumulator betting often involves combining several matches
based on intuition, popular predictions or attractive odds.

this creates several problems:

-   selections may lack sufficient statistical justification.
-   historical performance may be interpreted incorrectly.
-   multiple selections can introduce substantial cumulative risk.
-   attractive odds do not necessarily represent good betting value.
-   users often fail to maintain accurate historical prediction records.
-   apparent prediction accuracy may not translate into profitability.

the proposed application addresses these problems through systematic
data collection, statistical modelling, selection ranking, accumulator
optimisation and performance tracking.

## 1.3 product vision

build a football prediction application that makes every recommended
selection explainable, measurable and independently verifiable.

the long-term objective is to determine whether a disciplined
statistical methodology can generate positive returns over a
sufficiently large sample of predictions.

------------------------------------------------------------------------

# 2. product objectives

## 2.1 primary objectives

1.  automatically retrieve available football fixtures.
2.  collect historical and current team performance data.
3.  evaluate multiple betting markets for each eligible fixture.
4.  estimate the probability of individual betting outcomes.
5.  rank selections using statistical evidence.
6.  construct one daily accumulator targeting approximately 5.00 odds.
7.  calculate the estimated probability of the complete accumulator.
8.  identify potential betting value.
9.  record predictions before matches begin.
10. track results, accuracy, profitability and ROI.

## 2.2 secondary objectives

-   provide transparent explanations for selections.
-   identify weaknesses in the prediction methodology.
-   compare different leagues and betting markets.
-   support historical backtesting.
-   establish a foundation for future machine learning improvements.

## 2.3 non-objectives for the initial version

the first version will not include:

-   automated bet placement.
-   bookmaker account integration.
-   live in-play predictions.
-   automatic staking or bankroll management.
-   social features or community discussions.
-   user subscriptions and payment processing.
-   native android or ios applications.
-   advanced artificial intelligence chat interfaces.

these features can be considered after the prediction methodology has
been validated.

------------------------------------------------------------------------

# 3. target users

## primary user

an individual football bettor who wants to use statistical analysis to
identify and evaluate daily accumulator opportunities.

## future users

-   football statistics enthusiasts.
-   sports analysts.
-   disciplined recreational bettors.
-   subscribers interested in data-backed football predictions.

------------------------------------------------------------------------

# 4. core product functionality

the application will consist of seven primary modules.

1.  fixture collection.
2.  football data collection.
3.  match analysis and screening.
4.  prediction and probability engine.
5.  accumulator optimisation.
6.  prediction tracking.
7.  performance analytics.

------------------------------------------------------------------------

# 5. functional requirements

## module 1: fixture collection

**purpose:** retrieve and organise football matches scheduled for a
selected date.

### requirements

-   retrieve fixtures from the connected football data provider.
-   allow users to select a match date.
-   display home team and away team.
-   display league and competition.
-   display scheduled kickoff time.
-   display fixture status.
-   identify postponed and cancelled fixtures.
-   prevent duplicate fixture records.
-   support multiple leagues and competitions.

### fixture filters

-   match date.
-   country.
-   league.
-   competition.
-   fixture status.

### expected output

a central database of fixtures available for analysis.

------------------------------------------------------------------------

## module 2: football data collection

**purpose:** retrieve the information required to evaluate each fixture.

### data requirements

**a. historical performance**

-   previous match results.
-   goals scored.
-   goals conceded.
-   recent form.
-   home and away performance.
-   head-to-head records.

**b. league statistics**

-   league position.
-   points.
-   matches played.
-   wins, draws and losses.
-   goals scored and conceded.
-   goal difference.

**c. goals statistics**

-   over 1.5 frequency.
-   over 2.5 frequency.
-   over 3.5 frequency.
-   under 2.5 frequency.
-   under 3.5 frequency.
-   both teams to score frequency.
-   clean sheets.
-   failed to score.
-   first-half goals where available.

**d. advanced statistics**

-   expected goals (xG).
-   expected goals against (xGA).
-   attacking performance.
-   defensive performance.
-   shot statistics where available.

**e. team availability**

-   injuries.
-   suspensions.
-   expected lineups.
-   confirmed lineups when published.

### data quality requirements

the application must:

-   identify missing information.
-   record the data provider and retrieval time.
-   distinguish unavailable data from zero values.
-   avoid generating predictions from insufficient data.
-   record the data available at prediction time.
-   flag unreliable or outdated information.

missing data must never be silently interpreted as evidence supporting a
selection.

------------------------------------------------------------------------

## module 3: match analysis and screening

**purpose:** progressively reduce the fixture pool to matches worthy of
detailed evaluation.

### stage 1: initial screening

remove or flag fixtures that have:

-   insufficient historical data.
-   unreliable or incomplete statistics.
-   uncertain fixture information.
-   insufficient market availability.
-   competitions outside the configured coverage.

### stage 2: team performance analysis

evaluate each team's:

-   last five matches.
-   last ten matches.
-   overall season performance.
-   home or away performance.
-   goals scored and conceded.
-   consistency against comparable opponents.

recent matches should receive greater consideration than older matches,
but the application must avoid treating a small sample as conclusive
evidence.

### stage 3: head-to-head analysis

evaluate:

-   historical results.
-   average goals.
-   over/under frequency.
-   both teams to score frequency.
-   recency of previous encounters.

head-to-head statistics must receive limited influence because previous
meetings may involve different managers, squads and tactical
circumstances.

### stage 4: home and away analysis

the application must compare:

-   home team's home performance.
-   away team's away performance.
-   respective scoring averages.
-   respective defensive averages.
-   clean-sheet frequency.
-   failed-to-score frequency.

### stage 5: market evaluation

evaluate available markets independently:

-   match winner (1x2).
-   double chance.
-   over 1.5 goals.
-   over 2.5 goals.
-   over 3.5 goals.
-   under 2.5 goals.
-   under 3.5 goals.
-   both teams to score.
-   other supported markets in future versions.

the system must not assume that one market is suitable for every
fixture.

### stage 6: advanced screening

evaluate:

-   team news.
-   player availability.
-   expected lineups.
-   fixture congestion.
-   managerial changes.
-   competition context.
-   possible rotation.

if reliable team news is unavailable, the system should disclose that
limitation rather than inventing information.

------------------------------------------------------------------------

## module 4: prediction and probability engine

**purpose:** estimate the probability of available betting outcomes.

this module is the analytical foundation of the entire product.

### 4.1 initial prediction model

the first version should use a statistical model rather than an
arbitrary collection of weighted scores.

recommended starting approach:

**poisson-based goal prediction model**

the model estimates the expected goals of both teams using:

-   attacking strength.
-   defensive strength.
-   league scoring averages.
-   home advantage.
-   home and away performance.

the expected goals estimates are then used to generate a probability
distribution for possible match scores.

from this distribution, the application can estimate:

-   home win probability.
-   draw probability.
-   away win probability.
-   over/under probabilities.
-   both teams to score probability.
-   double chance probabilities.

a later version can introduce a Dixon-Coles adjustment to improve
modelling of low-scoring football results.

### 4.2 supplementary prediction factors

the model may incorporate:

-   recent form.
-   xG and xGA.
-   home and away splits.
-   opponent strength.
-   team availability.
-   head-to-head information.

these factors must be tested individually before being incorporated into
the final model.

### 4.3 probability calibration

raw model probabilities must not automatically be treated as reliable
real-world probabilities.

the system should evaluate calibration using historical predictions and
apply suitable calibration techniques when justified.

metrics should include:

-   Brier score.
-   log loss.
-   calibration curves.
-   prediction accuracy.
-   performance by market.

### 4.4 selection scoring

each market should receive a score based on:

-   estimated probability.
-   probability calibration.
-   data completeness.
-   statistical consistency.
-   available odds.
-   expected value.

the system must distinguish between:

**prediction probability:** estimated chance that the outcome occurs.

**confidence rating:** assessment of the quality and reliability of the
underlying analysis.

**expected value:** whether the available odds compensate for the
estimated probability of success.

these measurements must not be treated as interchangeable.

------------------------------------------------------------------------

## module 5: accumulator optimisation engine

**purpose:** identify the strongest combination of individual selections
targeting approximately 5.00 combined odds.

### 5.1 target odds

default target: 5.00 decimal odds.

the user should eventually be able to adjust this target.

### 5.2 combination rules

-   select from markets that pass minimum quality requirements.
-   prioritise probability calibration and potential value.
-   avoid unnecessary selections.
-   avoid duplicate or highly correlated outcomes.
-   avoid multiple selections from the same match in the initial
    version.
-   respect the available bookmaker odds.
-   do not force an accumulator when suitable selections are
    unavailable.

### 5.3 combined odds calculation

combined decimal odds are calculated by multiplying individual selection
odds.

example:

1.30 × 1.40 × 1.35 × 2.00 = 4.914

the system should display the exact combined odds.

### 5.4 accumulator probability

under the simplifying assumption that all selections are independent:

\[ P(`\text{accumulator}`{=tex}) = P_1 `\times `{=tex}P_2
`\times `{=tex}`\cdots `{=tex}`\times `{=tex}P_n \]

however, independence must not be assumed blindly.

the application should flag:

-   selections from the same fixture.
-   selections involving related competitions or teams.
-   correlated outcomes.
-   markets whose outcomes may be affected by shared conditions.

where reliable joint probability estimates are unavailable, the
application should disclose that the accumulator probability is an
approximation.

### 5.5 combination optimisation

the system should compare possible combinations using:

-   total odds.
-   estimated accumulator probability.
-   expected return.
-   correlation risk.
-   data quality.
-   number of selections.

the optimisation objective should not simply be the highest probability
or the closest possible odds to 5.00.

it should identify the combination with the strongest defensible
expected value and acceptable model uncertainty, subject to the target
odds constraint.

### 5.6 no-selection condition

if no combination satisfies the minimum requirements:

display:

**no recommended accumulator today.**

provide the reasons, such as:

-   insufficient suitable fixtures.
-   insufficient market data.
-   poor estimated value.
-   excessive correlation.
-   inadequate probability confidence.

------------------------------------------------------------------------

## module 6: prediction tracking

**purpose:** maintain an auditable record of all generated predictions.

### requirements

every prediction must be saved before kickoff.

store:

-   prediction date.
-   fixture identifier.
-   home team.
-   away team.
-   competition.
-   selected market.
-   bookmaker.
-   decimal odds.
-   estimated probability.
-   model version.
-   confidence score.
-   prediction timestamp.
-   actual result.
-   settlement status.

### accumulator tracking

store:

-   accumulator identifier.
-   selected predictions.
-   combined odds.
-   estimated probability.
-   actual outcome.
-   total stake.
-   potential return.
-   actual profit or loss.

### result statuses

-   pending.
-   won.
-   lost.
-   void.
-   postponed.
-   abandoned.

void selections must be handled according to the applicable bookmaker
settlement rules when calculating accumulator results.

------------------------------------------------------------------------

## module 7: performance analytics

**purpose:** determine whether the prediction methodology produces
reliable and profitable results.

### dashboard metrics

-   total accumulators.
-   won accumulators.
-   lost accumulators.
-   void accumulators.
-   accumulator win rate.
-   average combined odds.
-   total stakes.
-   total returns.
-   net profit/loss.
-   ROI.
-   average estimated probability.
-   Brier score for individual selections.
-   log loss for individual selections.

### calculation formulas

**accumulator win rate**

\[ `\frac{\text{winning accumulators}}`{=tex}
{`\text{settled accumulators}`{=tex}}`\times100`{=tex} \]

**ROI**

\[ `\frac{\text{net profit}}`{=tex}
{`\text{total stakes}`{=tex}}`\times100`{=tex} \]

**net profit**

\[ `\text{total returns}`{=tex}-`\text{total stakes}`{=tex} \]

the application must not report a positive ROI using only winning
predictions or exclude losses from its performance records.

### reporting periods

-   daily.
-   weekly.
-   monthly.
-   all-time.

### performance breakdowns

-   by league.
-   by competition.
-   by betting market.
-   by odds range.
-   by number of accumulator selections.
-   by prediction model version.

------------------------------------------------------------------------

# 6. initial statistical methodology

## 6.1 revised screening weights

the original weighting system is useful as a starting hypothesis, but it
should not be treated as scientifically established.

the initial experimental weighting will be:

  criterion                                          initial weight
  ------------------------------------------------ ----------------
  current form and opponent-adjusted performance                25%
  home/away performance                                         20%
  attacking and defensive statistics                            20%
  league and season performance                                 15%
  goals consistency and xG                                      15%
  team availability                                              5%
  **total**                                                **100%**

these weights are for an experimental ranking score, not direct
probability calculations.

the actual prediction model should estimate outcome probabilities from
historical data.

the weights should be compared against alternative configurations using
chronological backtesting.

## 6.2 historical testing

the application should test the model against historical fixtures.

requirements:

-   use chronological training and testing periods.
-   exclude information unavailable before kickoff.
-   account for changing team strength.
-   prevent future data leakage.
-   use historically available odds where possible.
-   evaluate different competitions separately.
-   record all tested model configurations.

the system must compare model performance against simple baselines,
including bookmaker implied probabilities where historical odds are
available.

## 6.3 performance target

the proposed 60--80% monthly accumulator win rate is not an accepted
product requirement.

at 5.00 decimal odds, the theoretical break-even win rate is 20% before
costs and bookmaker margin.

a 60% win rate would be exceptional and should not be used as a
development assumption.

the actual success criteria will be:

-   probability estimates that are reasonably calibrated.
-   positive ROI over a sufficiently large sample.
-   performance that survives out-of-sample testing.
-   transparent uncertainty.
-   no evidence that results depend on a small number of lucky wins.

------------------------------------------------------------------------

# 7. user interface and application pages

## page 1: dashboard

the main dashboard should display:

-   selected match date.
-   total fixtures retrieved.
-   fixtures successfully analysed.
-   shortlisted matches.
-   available qualifying selections.
-   accumulator status.
-   latest prediction performance.
-   monthly ROI.

primary action: analyse fixtures.

## page 2: fixtures

display all retrieved fixtures.

columns:

-   kickoff.
-   competition.
-   home team.
-   away team.
-   fixture status.
-   analysis status.

allow filtering by date and competition.

## page 3: match analysis

display detailed information for an individual fixture.

sections:

1.  fixture information.
2.  league standings.
3.  recent form.
4.  home and away performance.
5.  head-to-head analysis.
6.  goals statistics.
7.  xG statistics where available.
8.  team news.
9.  evaluated betting markets.
10. estimated probabilities.
11. available odds.
12. supporting evidence and risks.

## page 4: selection shortlist

display all qualifying betting selections.

columns:

-   fixture.
-   market.
-   odds.
-   estimated probability.
-   implied probability.
-   estimated expected value.
-   confidence rating.
-   selection status.

allow sorting by probability, expected value and confidence.

## page 5: daily accumulator

display the recommended accumulator.

include:

-   prediction date.
-   target odds.
-   actual combined odds.
-   number of selections.
-   individual selections.
-   individual probabilities.
-   individual odds.
-   estimated combined probability.
-   estimated expected return.
-   overall risk assessment.

provide a clear explanation of why each selection was included.

if no accumulator qualifies, display the reason.

## page 6: prediction history

display previous daily predictions.

allow filtering by:

-   date.
-   result.
-   competition.
-   market.
-   model version.

## page 7: performance analytics

display:

-   historical win rate.
-   ROI.
-   profit/loss.
-   accumulator performance.
-   market performance.
-   league performance.
-   probability calibration.

------------------------------------------------------------------------

# 8. recommended technology stack

the initial product should use a straightforward architecture that is
affordable to operate and easy to maintain.

  component               recommended technology
  ----------------------- --------------------------
  frontend                next.js
  programming language    typescript
  styling                 tailwind css
  backend                 python + fastapi
  statistical modelling   pandas, numpy, scipy
  database                supabase postgresql
  authentication          supabase auth
  scheduled jobs          github actions initially
  charts                  recharts
  deployment              vercel + render
  version control         github

### architectural approach

the frontend will communicate with the backend through an API.

the backend will:

1.  retrieve fixtures and football data.
2.  process and clean the data.
3.  calculate team statistics.
4.  generate probability estimates.
5.  evaluate betting markets.
6.  optimise accumulator combinations.
7.  save predictions and results.

supabase will store fixtures, team statistics, selections, predictions
and historical performance.

external API credentials must be stored securely on the server, never
exposed in frontend code.

------------------------------------------------------------------------

# 9. football data sources

the application should use external football APIs rather than manually
collecting statistics.

### api-football

website: https://www.api-football.com/

potential data:

-   fixtures.
-   results.
-   league standings.
-   head-to-head.
-   team statistics.
-   injuries.
-   lineups.
-   odds.
-   match predictions.

the provider advertises a free tier of 100 requests per day and a paid
plan starting at \$16 per month. coverage and historical-season
restrictions must be checked before implementation.

### football-data.org

website: https://www.football-data.org/

potential data:

-   fixtures.
-   historical results.
-   league tables.
-   competition information.

its free tier includes 12 competitions, fixtures, delayed scores and
league tables.

it is a useful alternative for an initial fixture and results database,
but does not provide everything needed for the complete prediction
engine.

### sportmonks

website: https://www.sportmonks.com/football-api/

potential data:

-   fixtures.
-   historical results.
-   team statistics.
-   lineups.
-   xG.
-   odds.
-   injuries.
-   player information.

its free plan is limited to selected competitions. paid plans and
additional data bundles should be evaluated only when necessary.

### data provider strategy

do not subscribe to several APIs immediately.

start with one provider and establish:

-   fixture coverage.
-   historical data availability.
-   statistical accuracy.
-   odds coverage.
-   request limits.
-   total operating cost.

the first provider should be selected based on the competitions we
actually intend to analyse.

------------------------------------------------------------------------

# 10. database structure

the initial database should contain the following tables.

### users

-   id
-   email
-   created_at

### competitions

-   id
-   provider_id
-   name
-   country
-   season

### teams

-   id
-   provider_id
-   name
-   competition_id

### fixtures

-   id
-   provider_id
-   home_team_id
-   away_team_id
-   competition_id
-   kickoff_time
-   status
-   home_score
-   away_score

### team_match_statistics

-   id
-   team_id
-   fixture_id
-   goals_scored
-   goals_conceded
-   xg
-   xga
-   home_or_away
-   match_date

### market_odds

-   id
-   fixture_id
-   bookmaker
-   market
-   selection
-   decimal_odds
-   captured_at

### predictions

-   id
-   fixture_id
-   market
-   selection
-   estimated_probability
-   confidence_score
-   model_version
-   odds
-   predicted_at
-   actual_outcome

### accumulators

-   id
-   prediction_date
-   target_odds
-   combined_odds
-   estimated_probability
-   status
-   total_stake
-   profit_loss
-   created_at

### accumulator_selections

-   id
-   accumulator_id
-   prediction_id
-   individual_odds
-   estimated_probability

the database should retain historical odds and prediction snapshots
rather than overwriting them with newer values.

------------------------------------------------------------------------

# 11. non-functional requirements

## performance

-   fixture retrieval should be efficient.
-   match analysis should avoid unnecessary API calls.
-   previously retrieved data should be cached.
-   the dashboard should load quickly.
-   the application should support batch processing.

## reliability

-   handle unavailable API services.
-   prevent duplicate predictions.
-   validate fixture information.
-   handle missing statistics.
-   maintain accurate settlement records.

## security

-   protect API keys.
-   use authenticated database access.
-   enforce appropriate database permissions.
-   validate user inputs.
-   avoid exposing private backend endpoints.

## transparency

-   every prediction must have an identifiable model version.
-   every selection must have supporting evidence.
-   every odds value must have a source and timestamp.
-   estimated probabilities must be distinguishable from actual results.
-   historical records must not be silently modified.

------------------------------------------------------------------------

# 12. MVP scope and development priorities

the MVP should not attempt to implement every proposed feature
immediately.

## version 1: functional personal MVP

**must-have features**

1.  daily fixture retrieval.
2.  historical results and team statistics.
3.  recent form calculations.
4.  home and away performance calculations.
5.  basic head-to-head analysis.
6.  initial poisson probability model.
7.  evaluation of selected betting markets.
8.  bookmaker odds retrieval.
9.  individual selection ranking.
10. daily accumulator optimiser targeting 5.00.
11. manual prediction result verification.
12. historical prediction dashboard.
13. basic ROI and win-rate calculations.

## version 1.1: model improvement

-   xG integration.
-   probability calibration.
-   better opponent-strength adjustments.
-   team availability integration.
-   correlation analysis.
-   chronological backtesting.
-   improved accumulator optimisation.

## version 2: advanced analytics

-   additional statistical models.
-   model comparison.
-   automated result settlement.
-   improved odds monitoring.
-   more competitions.
-   advanced performance reports.

## version 3: commercial product

-   user accounts.
-   free and premium tiers.
-   subscription management.
-   payment integration.
-   user-specific prediction history.
-   public performance transparency.

------------------------------------------------------------------------

# 13. acceptance criteria

the initial MVP will be considered functional when:

1.  it can retrieve fixtures for a selected date.
2.  it can retrieve the required historical statistics for supported
    competitions.
3.  it can calculate recent form and home/away performance.
4.  it can generate probability estimates for supported betting markets.
5.  it can rank qualifying selections.
6.  it can construct an accumulator close to 5.00 when qualifying
    opportunities exist.
7.  it can reject unsuitable combinations.
8.  it can calculate combined odds correctly.
9.  it can save predictions before kickoff.
10. it can record actual outcomes.
11. it can calculate historical win rate and ROI.
12. it can explain the statistical reasoning behind each selection.

a successful MVP does not require profitable predictions immediately. it
requires a reliable system capable of producing reproducible predictions
and measuring their actual performance.

------------------------------------------------------------------------

# 14. key risks and limitations

  -----------------------------------------------------------------------
  risk                                mitigation
  ----------------------------------- -----------------------------------
  inaccurate football data            validate providers and flag missing
                                      data

  insufficient historical samples     require minimum data thresholds

  overfitting                         use chronological out-of-sample
                                      testing

  bookmaker margin                    compare estimated probabilities
                                      with market-implied probabilities

  correlated selections               flag dependencies and avoid
                                      same-match combinations

  inaccurate team news                disclose source and freshness

  changing team strength              use time-weighted and
                                      opponent-adjusted data

  poor probability calibration        evaluate Brier score and log loss

  unrealistic performance             maintain complete prediction
  expectations                        records

  API cost increases                  cache data and restrict initial
                                      league coverage
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 15. development roadmap

## phase 1: foundation

-   initialise the project.
-   configure frontend and backend.
-   create the database.
-   connect the football data provider.
-   retrieve fixtures.
-   store historical results.

## phase 2: statistical engine

-   calculate team form.
-   calculate home and away performance.
-   calculate goals statistics.
-   implement the initial poisson model.
-   generate market probabilities.

## phase 3: selection engine

-   retrieve bookmaker odds.
-   calculate implied probabilities.
-   calculate expected value.
-   rank selections.
-   apply minimum quality requirements.

## phase 4: accumulator engine

-   generate candidate combinations.
-   calculate combined odds.
-   estimate accumulator probability.
-   account for selection dependencies.
-   rank suitable combinations.
-   implement the no-selection condition.

## phase 5: dashboard and tracking

-   build the dashboard.
-   build match analysis pages.
-   build accumulator display.
-   save prediction snapshots.
-   record match results.
-   calculate ROI and historical performance.

## phase 6: validation

-   backtest using historical data.
-   compare against baseline models.
-   evaluate different leagues and markets.
-   assess probability calibration.
-   monitor live forward-test performance.
-   refine the model using evidence.

------------------------------------------------------------------------

# 16. product success metrics

the following metrics will determine whether the product is performing
as intended.

  metric                      purpose
  --------------------------- -----------------------------------------------
  fixture coverage            measures data availability
  analysis completion rate    measures system reliability
  prediction coverage         measures how often suitable selections exist
  probability calibration     measures prediction reliability
  Brier score                 measures probability prediction error
  log loss                    penalises overconfident incorrect predictions
  accumulator win rate        measures settled accumulator outcomes
  net profit/loss             measures actual financial results
  ROI                         measures return relative to stakes
  out-of-sample performance   measures generalisation

there will be no guaranteed win-rate or profitability requirement.

the methodology must demonstrate credible performance against
appropriate baselines before commercialisation.

------------------------------------------------------------------------

# 17. final product principle

the application must follow one central rule:

**a 5.00 accumulator is a target, not a requirement that overrides
statistical evidence.**

the system should never invent confidence, manipulate probabilities or
select unsuitable fixtures simply to produce a daily prediction.

every recommendation must be supported by data, every prediction must be
recorded before kickoff, and every performance claim must be verifiable.

the long-term objective is not to produce the largest number of daily
predictions.

it is to establish whether a transparent, statistically defensible
football prediction methodology can produce sustainable positive returns
over time.

------------------------------------------------------------------------

# 18. implementation decisions and recommendations

## recommended decisions before development

  decision             recommendation
  -------------------- ---------------------------------------------------------
  prediction model     start with poisson, then test Dixon-Coles
  football data        start with one API provider
  initial coverage     selected leagues, not every league worldwide
  accumulator target   5.00, with a strict no-bet condition
  validation           historical backtesting followed by live forward testing

## recommended data providers

these are the providers worth investigating:

### api-football

website: https://www.api-football.com/

its free plan is advertised as providing 100 requests daily. its paid
plan and exact coverage should be checked before implementation.

### football-data.org

website: https://www.football-data.org/

useful for basic fixtures, results and standings. check the current
competition and request limits.

### sportmonks

website: https://www.sportmonks.com/football-api/

worth considering when more advanced statistics, xG, odds and team
information are required. check current plan limitations and pricing.

**provider recommendation:** test API-Football first, but design caching
and batch processing carefully. do not assume a free tier provides
unrestricted access to thousands of fixtures or every required
statistic.

## recommended development order

1.  **build the data foundation:** connect the API, retrieve fixtures,
    store results and calculate team statistics.
2.  **build the prediction engine:** implement the poisson model and
    generate probabilities for individual markets.
3.  **build the selection engine:** compare probabilities against
    available bookmaker odds and identify potential value.
4.  **build the 5.00 accumulator engine:** optimise combinations without
    forcing selections.
5.  **build tracking and validation:** save predictions, settle results
    and calculate ROI.

## final technical recommendation

do not start with an AI model or machine learning system. a well-tested
statistical model is a better foundation. machine learning can be
introduced when enough clean historical data exists to justify it.

the first version should be inexpensive to run and manageable as a solo
project.

**next development step:** translate this PRD into a technical
architecture, define the database schema and API requirements, and break
development into small implementation tasks.

------------------------------------------------------------------------

**end of product requirements document**
