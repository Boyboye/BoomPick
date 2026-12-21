"""End-to-end pipeline: fixtures -> analysis -> selection -> prediction logging -> settlement.

This is the only layer that knows about both infrastructure and domain logic.
Keeping orchestration here means the statistical modules stay pure and testable.
"""

import math
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from statistics import mean
from uuid import uuid4

from ..config import Settings
from ..domain.accumulator import OptimiserConfig, build_accumulator
from ..domain.enums import (
    AnalysisStatus,
    FixtureStatus,
    Market,
    Period,
    ResultStatus,
    SelectionName,
    SelectionStatus,
)
from ..domain.markets import market_probabilities
from ..domain.models import (
    AccumulatorPlan,
    AnalyticsSummary,
    AutomationRunRecord,
    CalibrationBucket,
    Competition,
    DataQuality,
    Fixture,
    FixtureView,
    GoalExpectancy,
    HeadToHeadSummary,
    LeagueBreakdown,
    ManualOddsRequest,
    MarketBreakdown,
    MarketOdd,
    MarketProbabilityView,
    MatchAnalysis,
    PredictionRecord,
    SelectionCandidate,
    SettlementSummary,
    Team,
    TeamFormSummary,
)
from ..domain.poisson import build_score_matrix, estimate_goal_expectancy
from ..domain.selection import (
    analysis_confidence,
    data_completeness,
    evaluate_candidate,
    rank_candidates,
)
from ..providers.base import FootballProvider, ProviderError
from ..repositories.base import Repository

MIN_HISTORY = 8
ANALYSIS_HISTORY = 20
H2H_LIMIT = 6
# PRD v1 market groups. BTTS and advanced markets are explicitly later.
V1_MARKETS = frozenset(
    {
        Market.MATCH_RESULT,
        Market.DOUBLE_CHANCE,
        Market.OVER_1_5,
        Market.OVER_2_5,
        Market.OVER_3_5,
        Market.UNDER_2_5,
        Market.UNDER_3_5,
        Market.DRAW_NO_BET,
    }
)
ODDS_MAX_AGE_HOURS = 24
MATCH_SETTLEMENT_WAIT_MINUTES = 115


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _evaluate_market_outcome(
    market: Market, selection: SelectionName, home_score: int, away_score: int
) -> str:
    """Return 'won', 'lost', or 'void' from final full-time scores."""
    total_goals = home_score + away_score
    if market == Market.MATCH_RESULT:
        if selection == SelectionName.HOME:
            return "won" if home_score > away_score else "lost"
        if selection == SelectionName.DRAW:
            return "won" if home_score == away_score else "lost"
        if selection == SelectionName.AWAY:
            return "won" if away_score > home_score else "lost"
    elif market == Market.DOUBLE_CHANCE:
        if selection == SelectionName.HOME_OR_DRAW:
            return "won" if home_score >= away_score else "lost"
        if selection == SelectionName.DRAW_OR_AWAY:
            return "won" if away_score >= home_score else "lost"
        if selection == SelectionName.HOME_OR_AWAY:
            return "won" if home_score != away_score else "lost"
    elif market == Market.DRAW_NO_BET:
        if home_score == away_score:
            return "void"
        if selection == SelectionName.HOME:
            return "won" if home_score > away_score else "lost"
        if selection == SelectionName.AWAY:
            return "won" if away_score > home_score else "lost"
    elif market == Market.OVER_1_5 and selection == SelectionName.OVER:
        return "won" if total_goals > 1.5 else "lost"
    elif market == Market.OVER_2_5 and selection == SelectionName.OVER:
        return "won" if total_goals > 2.5 else "lost"
    elif market == Market.OVER_3_5 and selection == SelectionName.OVER:
        return "won" if total_goals > 3.5 else "lost"
    elif market == Market.UNDER_2_5 and selection == SelectionName.UNDER:
        return "won" if total_goals < 2.5 else "lost"
    elif market == Market.UNDER_3_5 and selection == SelectionName.UNDER:
        return "won" if total_goals < 3.5 else "lost"
    elif market == Market.BTTS:
        both = home_score > 0 and away_score > 0
        if selection == SelectionName.YES:
            return "won" if both else "lost"
        if selection == SelectionName.NO:
            return "won" if not both else "lost"
    return "void"


class BoomPickService:
    def __init__(
        self, settings: Settings, provider: FootballProvider, repository: Repository
    ) -> None:
        self.settings = settings
        self.provider = provider
        self.repo = repository

    # ------------------------------------------------------------------
    # Fixtures
    # ------------------------------------------------------------------

    def _ensure_reference_data(self, fixtures: list[Fixture]) -> list[Fixture]:
        competitions = self.provider.get_competitions()
        competitions = [
            c
            for c in competitions
            if not self.settings.allowed_competition_ids
            or c.id in self.settings.allowed_competition_ids
        ]
        allowed_ids = {c.id for c in competitions}
        fixtures = [f for f in fixtures if not allowed_ids or f.competition_id in allowed_ids]

        needed = {f.competition_id for f in fixtures}
        teams: list[Team] = []
        for competition_id in needed:
            teams.extend(self.provider.get_teams(competition_id))
        self.repo.ensure_reference_data(competitions, teams)
        return fixtures

    def sync_fixtures(self, on_date: date) -> list[FixtureView]:
        fixtures = self._ensure_reference_data(self.provider.get_fixtures(on_date))
        self.repo.upsert_fixtures(fixtures)
        return self._fixture_views(self.repo.list_fixtures(on_date))

    def _fixture_views(self, fixtures: list[Fixture]) -> list[FixtureView]:
        views: list[FixtureView] = []
        for fixture in fixtures:
            home = self.repo.get_team(fixture.home_team_id)
            away = self.repo.get_team(fixture.away_team_id)
            competition = self.repo.get_competition(fixture.competition_id)
            analysis = self.repo.get_analysis(fixture.id)
            if analysis and analysis.status == AnalysisStatus.SKIPPED:
                analysis_status = AnalysisStatus.SKIPPED
            elif analysis:
                analysis_status = AnalysisStatus.ANALYSED
            else:
                analysis_status = AnalysisStatus.PENDING
            views.append(
                FixtureView(
                    id=fixture.id,
                    provider_id=fixture.provider_id,
                    home_team_id=fixture.home_team_id,
                    away_team_id=fixture.away_team_id,
                    home_team_name=home.name if home else fixture.home_team_id,
                    away_team_name=away.name if away else fixture.away_team_id,
                    competition_id=fixture.competition_id,
                    competition_name=competition.name if competition else fixture.competition_id,
                    country=competition.country if competition else "Unknown",
                    season=competition.season if competition else "Unknown",
                    kickoff_time=fixture.kickoff_time,
                    status=fixture.status,
                    analysis_status=analysis_status,
                    skip_reason=analysis.skip_reason if analysis else None,
                    home_score=fixture.home_score,
                    away_score=fixture.away_score,
                )
            )
        return views

    def fixtures(self, on_date: date) -> list[FixtureView]:
        stored = self.repo.list_fixtures(on_date)
        if not stored:
            return self.sync_fixtures(on_date)
        return self._fixture_views(stored)

    # ------------------------------------------------------------------
    # Analysis
    # ------------------------------------------------------------------

    @staticmethod
    def _result_for_team(fixture: Fixture, team_id: str) -> str | None:
        if fixture.home_score is None or fixture.away_score is None:
            return None
        if team_id == fixture.home_team_id:
            if fixture.home_score > fixture.away_score:
                return "W"
            return "D" if fixture.home_score == fixture.away_score else "L"
        if team_id == fixture.away_team_id:
            if fixture.away_score > fixture.home_score:
                return "W"
            return "D" if fixture.home_score == fixture.away_score else "L"
        return None

    def _team_form(self, team_id: str, history: list[Fixture]) -> TeamFormSummary:
        ordered = sorted(history, key=lambda f: f.kickoff_time, reverse=True)
        valid_matches = 0
        wins = draws = losses = clean_sheets = failed_to_score = 0
        goals_for = goals_against = 0
        home_for = home_against = away_for = away_against = 0
        home_matches = away_matches = 0
        last_five: list[str] = []

        for fixture in ordered:
            is_home = fixture.home_team_id == team_id
            if not is_home and fixture.away_team_id != team_id:
                continue
            gf = fixture.home_score if is_home else fixture.away_score
            ga = fixture.away_score if is_home else fixture.home_score
            if gf is None or ga is None:
                continue
            valid_matches += 1
            goals_for += gf
            goals_against += ga
            clean_sheets += int(ga == 0)
            failed_to_score += int(gf == 0)
            if is_home:
                home_matches += 1
                home_for += gf
                home_against += ga
            else:
                away_matches += 1
                away_for += gf
                away_against += ga
            result = self._result_for_team(fixture, team_id)
            if result == "W":
                wins += 1
            elif result == "D":
                draws += 1
            elif result == "L":
                losses += 1
            if len(last_five) < 5 and result:
                last_five.append(result)

        # Missing home/away split data stays None, never 0.0.
        return TeamFormSummary(
            team_id=team_id,
            matches=valid_matches,
            wins=wins,
            draws=draws,
            losses=losses,
            goals_for=goals_for,
            goals_against=goals_against,
            form_last_five=last_five,
            home_goals_for_avg=round(home_for / home_matches, 3) if home_matches else None,
            home_goals_against_avg=round(home_against / home_matches, 3) if home_matches else None,
            away_goals_for_avg=round(away_for / away_matches, 3) if away_matches else None,
            away_goals_against_avg=round(away_against / away_matches, 3) if away_matches else None,
            clean_sheets=clean_sheets,
            failed_to_score=failed_to_score,
        )

    @staticmethod
    def _h2h_summary(home_team_id: str, meetings: list[Fixture]) -> HeadToHeadSummary:
        ordered = sorted(meetings, key=lambda f: f.kickoff_time, reverse=True)
        wins = draws = losses = 0
        total_goals = 0.0
        over = 0
        btts = 0
        counted = 0
        for fixture in ordered:
            if fixture.home_score is None or fixture.away_score is None:
                continue
            result = BoomPickService._result_for_team(fixture, home_team_id)
            if result == "W":
                wins += 1
            elif result == "D":
                draws += 1
            elif result == "L":
                losses += 1
            total_goals += fixture.home_score + fixture.away_score
            over += int(fixture.home_score + fixture.away_score > 2.5)
            btts += int(fixture.home_score > 0 and fixture.away_score > 0)
            counted += 1
        return HeadToHeadSummary(
            matches=counted,
            home_wins=wins,
            draws=draws,
            away_wins=losses,
            avg_goals=round(total_goals / counted, 3) if counted else 0.0,
            over_2_5_frequency=round(over / counted, 3) if counted else 0.0,
            btts_frequency=round(btts / counted, 3) if counted else 0.0,
        )

    @staticmethod
    def _market_probability_views(
        probabilities: dict[tuple[Market, SelectionName], float],
        odds: list[MarketOdd],
    ) -> list[MarketProbabilityView]:
        odd_lookup: dict[tuple[Market, SelectionName], MarketOdd] = {}
        for odd in odds:
            key = (odd.market, odd.selection)
            # Prefer manual SportyBet odds over automated generic bookmaker odds if both exist.
            existing = odd_lookup.get(key)
            if existing is None or "sportybet" in odd.bookmaker.lower():
                odd_lookup[key] = odd

        views: list[MarketProbabilityView] = []
        for (market, selection), prob in probabilities.items():
            if market not in V1_MARKETS:
                continue
            fair = round(1.0 / prob, 4) if prob > 0.001 else None
            matched = odd_lookup.get((market, selection))
            implied = round(1.0 / matched.decimal_odds, 6) if matched else None
            ev = round(prob * matched.decimal_odds - 1.0, 6) if matched else None
            views.append(
                MarketProbabilityView(
                    market=market,
                    selection=selection,
                    probability=round(prob, 6),
                    fair_odds=fair,
                    bookmaker_odds=matched.decimal_odds if matched else None,
                    bookmaker=matched.bookmaker if matched else None,
                    implied_probability=implied,
                    expected_value=ev,
                )
            )
        return views

    def _build_candidates(
        self,
        fixture: Fixture,
        competition: Competition | None,
        analysis: MatchAnalysis,
        expectancy: GoalExpectancy,
        odds: list[MarketOdd],
        probabilities: dict,
    ) -> list[SelectionCandidate]:
        competition_name = competition.name if competition else fixture.competition_id
        home = self.repo.get_team(fixture.home_team_id)
        away = self.repo.get_team(fixture.away_team_id)
        label = f"{home.name if home else fixture.home_team_id} vs {away.name if away else fixture.away_team_id}"
        confidence = analysis_confidence(analysis)
        completeness = data_completeness(analysis.data_quality)
        evidence = [
            f"Poisson expected goals: {expectancy.home:.2f} (home) vs {expectancy.away:.2f} (away).",
            (
                f"Recent form: {''.join(analysis.home_form.form_last_five) or 'n/a'} vs "
                f"{''.join(analysis.away_form.form_last_five) or 'n/a'}."
            ),
            f"{analysis.home_form.matches}/{analysis.away_form.matches} historical matches available.",
        ]
        risks = list(analysis.risks)

        candidates: list[SelectionCandidate] = []
        for odd in odds:
            if odd.market not in V1_MARKETS:
                continue
            probability = probabilities.get((odd.market, odd.selection))
            if probability is None:
                continue
            candidate = SelectionCandidate(
                id=f"{fixture.id}:{odd.market.value}:{odd.selection.value}",
                fixture_id=fixture.id,
                fixture_label=label,
                competition_name=competition_name,
                kickoff_time=fixture.kickoff_time,
                market=odd.market,
                selection=odd.selection,
                bookmaker=odd.bookmaker,
                odds=odd.decimal_odds,
                implied_probability=round(1.0 / odd.decimal_odds, 6),
                estimated_probability=round(probability, 6),
                expected_value=round(probability * odd.decimal_odds - 1.0, 6),
                confidence=confidence,
                data_completeness=completeness,
                evidence=evidence,
                risks=risks,
                model_version=expectancy.model_version,
            )
            candidates.append(
                evaluate_candidate(
                    candidate,
                    self.settings.min_selection_probability,
                    self.settings.min_expected_value,
                    self.settings.min_confidence,
                )
            )
        return candidates

    def _log_pre_kickoff_predictions(
        self,
        on_date: date,
        candidates: list[SelectionCandidate],
        is_sandbox: bool = False,
    ) -> int:
        """Persist immutable pre-kickoff snapshots for qualified selections."""
        now = _utcnow()
        to_save: list[PredictionRecord] = []
        for candidate in candidates:
            if candidate.status != SelectionStatus.QUALIFIED:
                continue
            fixture = self.repo.get_fixture(candidate.fixture_id)
            if fixture is None or fixture.kickoff_time <= now:
                # Never create predictions after kickoff.
                continue
            fair = (
                round(1.0 / candidate.estimated_probability, 4)
                if candidate.estimated_probability > 0.001
                else None
            )
            to_save.append(
                PredictionRecord(
                    id=candidate.id,
                    prediction_date=on_date,
                    fixture_id=candidate.fixture_id,
                    fixture_label=candidate.fixture_label,
                    competition_name=candidate.competition_name,
                    market=candidate.market,
                    selection=candidate.selection,
                    bookmaker=candidate.bookmaker,
                    odds=candidate.odds,
                    fair_odds=fair,
                    estimated_probability=candidate.estimated_probability,
                    expected_value=candidate.expected_value,
                    confidence=candidate.confidence,
                    model_version=candidate.model_version,
                    predicted_at=now,
                    stake_kobo=self.settings.default_stake_kobo,
                    is_sandbox=is_sandbox,
                )
            )
        if not to_save:
            return 0
        return self.repo.save_predictions(to_save)

    def run_analysis(
        self, on_date: date, log_run: bool = True, is_sandbox: bool = False
    ) -> tuple[dict, list[str]]:
        """Analyse fixtures for a date, log pre-kickoff predictions, and record automation run."""
        run_id = str(uuid4())
        started_at = _utcnow()
        if log_run:
            self.repo.save_automation_run(
                AutomationRunRecord(
                    id=run_id,
                    job_type="daily_pipeline",
                    target_date=on_date,
                    started_at=started_at,
                    status="running",
                )
            )

        try:
            fixtures = self.sync_fixtures(on_date)
        except ProviderError as exc:
            if log_run:
                self.repo.save_automation_run(
                    AutomationRunRecord(
                        id=run_id,
                        job_type="daily_pipeline",
                        target_date=on_date,
                        started_at=started_at,
                        finished_at=_utcnow(),
                        status="failed",
                        error_summary=str(exc),
                    )
                )
            raise

        analysable = [
            f for f in fixtures if f.status in {FixtureStatus.SCHEDULED, FixtureStatus.LIVE}
        ]
        analysed = skipped = 0
        candidates: list[SelectionCandidate] = []
        reused_analysis = False
        provider_errors: list[str] = []

        for view in analysable:
            fixture = self.repo.get_fixture(view.id)
            if fixture is None:
                continue
            existing = self.repo.get_analysis(fixture.id)
            if existing and existing.status == AnalysisStatus.ANALYSED:
                analysed += 1
                reused_analysis = True
                continue

            try:
                home_history = self.provider.get_finished_fixtures(
                    fixture.home_team_id, on_date, ANALYSIS_HISTORY
                )
                away_history = self.provider.get_finished_fixtures(
                    fixture.away_team_id, on_date, ANALYSIS_HISTORY
                )
                provider_odds = self.provider.get_odds(fixture.id)
                if provider_odds:
                    self.repo.save_odds(provider_odds)
                h2h_meetings = self.provider.get_head_to_head(
                    fixture.home_team_id, fixture.away_team_id, H2H_LIMIT
                )
            except ProviderError as exc:
                provider_errors.append(f"{view.label}: {exc}")
                skipped += 1
                continue

            home_form = self._team_form(fixture.home_team_id, home_history)
            away_form = self._team_form(fixture.away_team_id, away_history)

            stat_missing: list[str] = []
            if home_form.matches < MIN_HISTORY:
                stat_missing.append("insufficient_home_history")
            if away_form.matches < MIN_HISTORY:
                stat_missing.append("insufficient_away_history")
            if home_form.home_goals_for_avg is None or home_form.home_goals_against_avg is None:
                stat_missing.append("missing_home_split_stats")
            if away_form.away_goals_for_avg is None or away_form.away_goals_against_avg is None:
                stat_missing.append("missing_away_split_stats")

            all_odds = self.repo.list_odds(fixture.id)
            soft_missing: list[str] = []
            if not all_odds:
                soft_missing.append("no_bookmaker_odds")
            stale_odds = bool(all_odds) and any(
                _utcnow() - odd.captured_at > timedelta(hours=ODDS_MAX_AGE_HOURS)
                for odd in all_odds
            )
            if not h2h_meetings:
                soft_missing.append("no_head_to_head_data")

            all_missing = stat_missing + soft_missing
            quality = DataQuality(
                complete=not all_missing and not stale_odds,
                missing_fields=all_missing,
                stale=stale_odds,
                provider=self.provider.name,
                retrieved_at=_utcnow(),
                notes=["team news unavailable in v1; no availability data assumed"],
            )
            risks = [
                "Head-to-head statistics receive limited influence: previous meetings may involve different squads.",
                "Team news and lineups are unavailable; no availability assumptions were applied.",
            ]

            if stat_missing:
                analysis = MatchAnalysis(
                    fixture_id=fixture.id,
                    status=AnalysisStatus.SKIPPED,
                    data_quality=quality,
                    home_form=home_form,
                    away_form=away_form,
                    h2h=self._h2h_summary(fixture.home_team_id, h2h_meetings),
                    goal_expectancy=None,
                    market_probabilities=[],
                    evidence=[],
                    risks=risks,
                    skip_reason="insufficient_data: " + ", ".join(stat_missing),
                )
                self.repo.set_analysis(analysis)
                skipped += 1
                continue

            expectancy = estimate_goal_expectancy(
                home_form,
                away_form,
                model_version=self.settings.model_version,
            )
            matrix = build_score_matrix(expectancy.home, expectancy.away)
            probabilities = market_probabilities(matrix)
            prob_views = self._market_probability_views(probabilities, all_odds)
            evidence = [
                f"Poisson expected goals: {expectancy.home:.2f} (home) vs {expectancy.away:.2f} (away).",
                f"Sample depth: {home_form.matches} home-team / {away_form.matches} away-team completed matches.",
            ]

            analysis = MatchAnalysis(
                fixture_id=fixture.id,
                status=AnalysisStatus.ANALYSED,
                data_quality=quality,
                home_form=home_form,
                away_form=away_form,
                h2h=self._h2h_summary(fixture.home_team_id, h2h_meetings),
                goal_expectancy=expectancy,
                market_probabilities=prob_views,
                evidence=evidence,
                risks=risks,
            )

            competition = self.repo.get_competition(fixture.competition_id)
            fixture_candidates = (
                self._build_candidates(
                    fixture, competition, analysis, expectancy, all_odds, probabilities
                )
                if all_odds
                else []
            )
            if fixture_candidates:
                self.repo.set_selections(fixture_candidates)
            self.repo.set_analysis(analysis)
            candidates.extend(fixture_candidates)
            analysed += 1

        if reused_analysis:
            candidates.extend(self.repo.list_selections(on_date))
        candidates = list({c.id: c for c in candidates}.values())

        logged_count = self._log_pre_kickoff_predictions(on_date, candidates, is_sandbox=is_sandbox)
        settlement = self.settle_pending_predictions()

        config = OptimiserConfig(
            target_odds=self.settings.target_odds,
            tolerance=self.settings.odds_tolerance,
            min_expected_value=self.settings.min_expected_value,
            max_legs=self.settings.max_accumulator_legs,
        )
        plan = build_accumulator(on_date, candidates, config, self.settings.model_version)
        reasons = [plan.reason] if plan.reason else []
        if provider_errors:
            reasons.extend(provider_errors)

        if log_run:
            run_status = "partial" if provider_errors else "success"
            self.repo.save_automation_run(
                AutomationRunRecord(
                    id=run_id,
                    job_type="daily_pipeline",
                    target_date=on_date,
                    started_at=started_at,
                    finished_at=_utcnow(),
                    status=run_status,
                    fixtures_fetched=len(fixtures),
                    fixtures_analysed=analysed,
                    fixtures_skipped=skipped,
                    predictions_logged=logged_count,
                    predictions_settled=settlement.settled,
                    error_summary="; ".join(provider_errors) if provider_errors else None,
                )
            )

        summary = {
            "date": on_date,
            "fixtures_retrieved": len(fixtures),
            "fixtures_analysed": analysed,
            "fixtures_skipped": skipped,
            "qualifying_selections": sum(
                1 for c in candidates if c.status == SelectionStatus.QUALIFIED
            ),
            "predictions_logged": logged_count,
            "predictions_settled": settlement.settled,
            "accumulator_recommended": plan.recommended,
            "reasons": reasons,
        }
        return summary, reasons

    def get_analysis(self, fixture_id: str) -> MatchAnalysis | None:
        return self.repo.get_analysis(fixture_id)

    def add_manual_odds(
        self, fixture_id: str, payload: ManualOddsRequest
    ) -> list[MarketProbabilityView]:
        """Store manually entered bookmaker odds (e.g. SportyBet) and re-evaluate EV."""
        fixture = self.repo.get_fixture(fixture_id)
        if fixture is None:
            raise KeyError("Fixture not found")

        odd = MarketOdd(
            fixture_id=fixture_id,
            bookmaker=payload.bookmaker.strip(),
            market=payload.market,
            selection=payload.selection,
            decimal_odds=payload.decimal_odds,
            captured_at=_utcnow(),
        )
        self.repo.save_odds([odd])

        analysis = self.repo.get_analysis(fixture_id)
        if analysis is None or analysis.goal_expectancy is None:
            return []

        matrix = build_score_matrix(analysis.goal_expectancy.home, analysis.goal_expectancy.away)
        probabilities = market_probabilities(matrix)
        all_odds = self.repo.list_odds(fixture_id)
        prob_views = self._market_probability_views(probabilities, all_odds)
        updated_missing = [m for m in analysis.data_quality.missing_fields if m != "no_bookmaker_odds"]
        updated_quality = analysis.data_quality.model_copy(
            update={"missing_fields": updated_missing, "complete": not updated_missing}
        )
        updated_analysis = analysis.model_copy(
            update={"market_probabilities": prob_views, "data_quality": updated_quality}
        )
        self.repo.set_analysis(updated_analysis)

        competition = self.repo.get_competition(fixture.competition_id)
        candidates = self._build_candidates(
            fixture, competition, updated_analysis, analysis.goal_expectancy, all_odds, probabilities
        )
        if candidates:
            self.repo.set_selections(candidates)
            self._log_pre_kickoff_predictions(fixture.kickoff_time.date(), candidates)
        return prob_views

    # ------------------------------------------------------------------
    # Selections + accumulator
    # ------------------------------------------------------------------

    def selections(self, on_date: date, sort_by: str = "ev") -> list[SelectionCandidate]:
        return rank_candidates(self.repo.list_selections(on_date), sort_by)

    def accumulator(self, on_date: date, target: float | None = None) -> AccumulatorPlan:
        config = OptimiserConfig(
            target_odds=target if target is not None else self.settings.target_odds,
            tolerance=self.settings.odds_tolerance,
            min_expected_value=self.settings.min_expected_value,
            max_legs=self.settings.max_accumulator_legs,
        )
        return build_accumulator(
            on_date,
            self.repo.list_selections(on_date),
            config,
            self.settings.model_version,
        )

    def generate_accumulator(
        self, on_date: date, target: float | None, stake: float
    ) -> AccumulatorPlan:
        plan = self.accumulator(on_date, target)
        if not plan.recommended:
            return plan

        existing = next(
            (a for a in self.repo.list_accumulators() if a.prediction_date == on_date),
            None,
        )
        if existing:
            plan.saved = True
            plan.accumulator_id = existing.id
            return plan

        predictions: list[PredictionRecord] = []
        now = _utcnow()
        for leg in plan.selections:
            fixture = self.repo.get_fixture(leg.fixture_id)
            if fixture is not None and fixture.kickoff_time <= now:
                continue
            prediction = PredictionRecord(
                id=f"{leg.fixture_id}:{leg.market.value}:{leg.selection.value}",
                prediction_date=on_date,
                fixture_id=leg.fixture_id,
                fixture_label=leg.fixture_label,
                competition_name="Unknown",
                market=leg.market,
                selection=leg.selection,
                bookmaker="MockBook",
                odds=leg.odds,
                fair_odds=round(1.0 / leg.estimated_probability, 4)
                if leg.estimated_probability > 0.001
                else None,
                estimated_probability=leg.estimated_probability,
                confidence=0.0,
                model_version=plan.model_version,
                predicted_at=now,
                stake_kobo=round(stake * 100),
            )
            for candidate in self.repo.list_selections(on_date):
                if candidate.id == prediction.id:
                    prediction.competition_name = candidate.competition_name
                    prediction.confidence = candidate.confidence
                    prediction.bookmaker = candidate.bookmaker
                    prediction.expected_value = candidate.expected_value
                    break
            leg.prediction_id = prediction.id
            predictions.append(prediction)

        if predictions:
            self.repo.save_predictions(predictions)
        record = self.repo.save_accumulator(plan, stake)
        plan.saved = True
        plan.accumulator_id = record.id
        return plan

    # ------------------------------------------------------------------
    # Tracking + settlement + analytics
    # ------------------------------------------------------------------

    def predictions(self, filters: dict | None = None) -> list[PredictionRecord]:
        return self.repo.list_predictions(filters)

    def update_result(
        self, prediction_id: str, status: ResultStatus, actual_outcome: bool | None
    ) -> PredictionRecord | None:
        return self.repo.update_prediction_result(prediction_id, status, actual_outcome)

    def settle_pending_predictions(self, log_run: bool = False) -> SettlementSummary:
        """Fetch completed scores for pending pre-kickoff predictions and settle them."""
        now = _utcnow()
        run_id = str(uuid4())
        pending = self.repo.list_predictions({"result": ResultStatus.PENDING})
        summary = SettlementSummary(checked=len(pending))

        for pred in pending:
            fixture = self.repo.get_fixture(pred.fixture_id)
            if fixture is None:
                summary.still_pending += 1
                continue

            if fixture.status not in {
                FixtureStatus.FINISHED,
                FixtureStatus.POSTPONED,
                FixtureStatus.CANCELLED,
            }:
                ready_for_check = (
                    fixture.kickoff_time <= now
                    if self.provider.name == "mock"
                    else fixture.kickoff_time + timedelta(minutes=MATCH_SETTLEMENT_WAIT_MINUTES) <= now
                )
                if ready_for_check:
                    try:
                        refreshed = self.provider.get_fixture_result(fixture)
                        if refreshed is not None:
                            fixture = (
                                self.repo.update_fixture_result(
                                    fixture.id,
                                    refreshed.status,
                                    refreshed.home_score,
                                    refreshed.away_score,
                                )
                                or refreshed
                            )
                    except ProviderError as exc:
                        summary.errors.append(f"{pred.fixture_label}: {exc}")

            if fixture.status in {FixtureStatus.POSTPONED, FixtureStatus.CANCELLED}:
                self.repo.settle_prediction(
                    prediction_id=pred.id,
                    status=ResultStatus.VOID,
                    actual_outcome=None,
                    profit_loss_kobo=0,
                    settled_at=now,
                )
                summary.settled += 1
                summary.void += 1
                continue

            if (
                fixture.status == FixtureStatus.FINISHED
                and fixture.home_score is not None
                and fixture.away_score is not None
            ):
                outcome_str = _evaluate_market_outcome(
                    pred.market, pred.selection, fixture.home_score, fixture.away_score
                )
                if outcome_str == "won":
                    pnl = round(pred.stake_kobo * (pred.odds - 1.0))
                    status = ResultStatus.WON
                    actual_outcome: bool | None = True
                    summary.won += 1
                elif outcome_str == "lost":
                    pnl = -pred.stake_kobo
                    status = ResultStatus.LOST
                    actual_outcome = False
                    summary.lost += 1
                else:
                    pnl = 0
                    status = ResultStatus.VOID
                    actual_outcome = None
                    summary.void += 1

                self.repo.settle_prediction(
                    prediction_id=pred.id,
                    status=status,
                    actual_outcome=actual_outcome,
                    profit_loss_kobo=pnl,
                    settled_at=now,
                    final_home_score=fixture.home_score,
                    final_away_score=fixture.away_score,
                )
                summary.settled += 1
            else:
                summary.still_pending += 1

        if log_run:
            self.repo.save_automation_run(
                AutomationRunRecord(
                    id=run_id,
                    job_type="settlement",
                    target_date=now.date(),
                    started_at=now,
                    finished_at=_utcnow(),
                    status="partial" if summary.errors else "success",
                    predictions_settled=summary.settled,
                    error_summary="; ".join(summary.errors) if summary.errors else None,
                )
            )
        return summary

    def automation_runs(self, limit: int = 30) -> list[AutomationRunRecord]:
        return self.repo.list_automation_runs(limit)

    def clear_sandbox_predictions(self) -> int:
        return self.repo.clear_sandbox_predictions()

    def analytics(self, period: Period) -> AnalyticsSummary:
        now = _utcnow()
        accumulators = self.repo.list_accumulators()
        if period != Period.ALL:
            days = {Period.DAY: 1, Period.WEEK: 7, Period.MONTH: 30}[period]
            cutoff = now.date() - timedelta(days=days)
            accumulators = [a for a in accumulators if a.prediction_date >= cutoff]

        acc_won = [a for a in accumulators if a.status == ResultStatus.WON]
        acc_lost = [a for a in accumulators if a.status == ResultStatus.LOST]
        acc_void = [a for a in accumulators if a.status == ResultStatus.VOID]
        acc_pending = [a for a in accumulators if a.status == ResultStatus.PENDING]
        acc_settled = len(acc_won) + len(acc_lost) + len(acc_void)
        total_stakes = sum(a.total_stake for a in accumulators)
        total_returns = sum(a.potential_return for a in acc_won)
        net_profit = round(total_returns - total_stakes, 2)

        # Individual prediction metrics are kept strictly separate from accumulators.
        predictions = self.repo.list_predictions({"date": None})
        if period != Period.ALL:
            days = {Period.DAY: 1, Period.WEEK: 7, Period.MONTH: 30}[period]
            cutoff = now.date() - timedelta(days=days)
            predictions = [p for p in predictions if p.prediction_date >= cutoff]

        pred_won = [p for p in predictions if p.result_status == ResultStatus.WON]
        pred_lost = [p for p in predictions if p.result_status == ResultStatus.LOST]
        pred_void = [p for p in predictions if p.result_status == ResultStatus.VOID]
        pred_pending = [p for p in predictions if p.result_status == ResultStatus.PENDING]
        decided = len(pred_won) + len(pred_lost)
        pred_win_rate = round((len(pred_won) / decided) * 100, 2) if decided else 0.0

        settled_non_void = pred_won + pred_lost
        pred_stakes_kobo = sum(p.stake_kobo for p in settled_non_void)
        pred_pnl_kobo = sum(
            (
                p.profit_loss_kobo
                if p.profit_loss_kobo is not None
                else (
                    round(p.stake_kobo * (p.odds - 1.0))
                    if p.result_status == ResultStatus.WON
                    else (-p.stake_kobo if p.result_status == ResultStatus.LOST else 0)
                )
            )
            for p in settled_non_void
        )
        pred_returns_kobo = pred_stakes_kobo + pred_pnl_kobo
        pred_roi = round((pred_pnl_kobo / pred_stakes_kobo) * 100, 2) if pred_stakes_kobo else 0.0

        settled_predictions = [p for p in predictions if p.actual_outcome is not None]
        brier = log_loss = None
        if settled_predictions:
            clamped = [
                min(max(p.estimated_probability, 1e-6), 1 - 1e-6) for p in settled_predictions
            ]
            outcomes = [int(p.actual_outcome) for p in settled_predictions]
            brier = round(mean((p - y) ** 2 for p, y in zip(clamped, outcomes)), 6)
            log_loss = round(
                mean(
                    -(y * math.log(p) + (1 - y) * math.log(1 - p))
                    for p, y in zip(clamped, outcomes)
                ),
                6,
            )

        by_market_map: dict[str, list[PredictionRecord]] = defaultdict(list)
        by_league_map: dict[str, list[PredictionRecord]] = defaultdict(list)
        for prediction in settled_predictions:
            by_market_map[prediction.market.value].append(prediction)
            by_league_map[prediction.competition_name].append(prediction)

        def breakdown(groups: dict[str, list[PredictionRecord]], key_name: str) -> list:
            rows = []
            for key, items in groups.items():
                wins = sum(1 for p in items if p.result_status == ResultStatus.WON)
                stakes = len(items) * 1.0
                returns = sum(p.odds for p in items if p.result_status == ResultStatus.WON)
                rows.append(
                    {
                        key_name: key,
                        "count": len(items),
                        "wins": wins,
                        "roi": round(((returns - stakes) / stakes) * 100, 2) if stakes else 0.0,
                    }
                )
            return sorted(rows, key=lambda row: row["count"], reverse=True)

        buckets: list[CalibrationBucket] = []
        for index in range(5):
            lower = index * 0.2
            upper = lower + 0.2
            items = [
                p
                for p in settled_predictions
                if lower <= p.estimated_probability < upper
                or (index == 4 and p.estimated_probability == 1.0)
            ]
            if not items:
                continue
            buckets.append(
                CalibrationBucket(
                    bucket=f"{int(lower * 100)}-{int(upper * 100)}%",
                    count=len(items),
                    actual_rate=round(sum(int(p.actual_outcome) for p in items) / len(items), 3),
                    average_estimated=round(mean(p.estimated_probability for p in items), 3),
                )
            )

        return AnalyticsSummary(
            period=period,
            total_predictions=len(predictions),
            predictions_won=len(pred_won),
            predictions_lost=len(pred_lost),
            predictions_void=len(pred_void),
            predictions_pending=len(pred_pending),
            prediction_win_rate=pred_win_rate,
            prediction_total_stakes_kobo=pred_stakes_kobo,
            prediction_total_returns_kobo=pred_returns_kobo,
            prediction_net_profit_kobo=pred_pnl_kobo,
            prediction_roi=pred_roi,
            min_sample_size=self.settings.min_sample_size,
            sample_size_met=decided >= self.settings.min_sample_size,
            total_accumulators=len(accumulators),
            won=len(acc_won),
            lost=len(acc_lost),
            void=len(acc_void),
            pending=len(acc_pending),
            win_rate=round((len(acc_won) / acc_settled) * 100, 2) if acc_settled else 0.0,
            average_combined_odds=round(mean(a.combined_odds for a in accumulators), 3)
            if accumulators
            else 0.0,
            total_stakes=round(total_stakes, 2),
            total_returns=round(total_returns, 2),
            net_profit=net_profit,
            roi=round((net_profit / total_stakes) * 100, 2) if total_stakes else 0.0,
            average_estimated_probability=round(
                mean(a.estimated_probability for a in accumulators), 4
            )
            if accumulators
            else 0.0,
            brier_score=brier,
            log_loss=log_loss,
            by_market=[MarketBreakdown(**row) for row in breakdown(by_market_map, "market")],
            by_league=[LeagueBreakdown(**row) for row in breakdown(by_league_map, "competition")],
            calibration=buckets,
        )
