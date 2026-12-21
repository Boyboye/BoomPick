"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  ApiError,
  addManualOdds,
  getAnalysis,
  getFixtures,
  getSelections,
  todayISO,
} from "@/lib/api";
import {
  formatDate,
  formatDateTime,
  formatOdds,
  formatPercent,
  formatSignedPercent,
  formatTime,
  marketLabel,
  marketSelectionLabel,
} from "@/lib/format";
import type {
  FixtureView,
  Market,
  MarketProbabilityView,
  MatchAnalysis,
  SelectionCandidate,
  SelectionName,
  TeamFormSummary,
} from "@/lib/types";
import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  FieldLabel,
  KeyValue,
  LoadingState,
  PageHeader,
  ProbabilityBar,
  Section,
  SelectInput,
  StatCard,
  TextInput,
} from "@/components/ui";

type LoadState = "loading" | "ready" | "error";

const V1_MARKETS: Market[] = [
  "1x2",
  "double_chance",
  "over_1_5",
  "over_2_5",
  "over_3_5",
  "under_2_5",
  "under_3_5",
  "draw_no_bet",
];

const SELECTIONS_BY_MARKET: Record<Market, SelectionName[]> = {
  "1x2": ["home", "draw", "away"],
  double_chance: ["home_or_draw", "draw_or_away", "home_or_away"],
  over_1_5: ["over"],
  over_2_5: ["over"],
  over_3_5: ["over"],
  under_2_5: ["under"],
  under_3_5: ["under"],
  draw_no_bet: ["home", "away"],
  btts: ["yes", "no"],
};

function fmtAvg(value: number | null | undefined): string {
  return value === null || value === undefined ? "Unknown (missing)" : value.toFixed(2);
}

function FormDots({ form }: { form: string[] }) {
  if (!form.length) return <span className="text-[var(--text-soft)]">No recent form</span>;
  return (
    <div className="flex flex-wrap gap-1.5">
      {form.slice(0, 5).map((r, i) => {
        const tone =
          r.toUpperCase() === "W" ? "green" : r.toUpperCase() === "D" ? "amber" : "red";
        return (
          <span
            key={`${r}-${i}`}
            title={`Result ${i + 1}: ${r}`}
            className={`flex h-6 w-6 items-center justify-center rounded text-xs font-bold ${
              tone === "green"
                ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                : tone === "amber"
                  ? "bg-[var(--warn-soft)] text-[var(--warn)]"
                  : "bg-[var(--danger-soft)] text-[var(--danger)]"
            }`}
          >
            {r.slice(0, 1).toUpperCase()}
          </span>
        );
      })}
    </div>
  );
}

function FormPanel({ title, form }: { title: string; form: TeamFormSummary }) {
  return (
    <div className="rounded-lg border border-[var(--border)] bg-[var(--bg-panel-alt)] px-4 py-3">
      <div className="mb-2 flex items-center justify-between gap-3">
        <h4 className="text-sm font-semibold text-[var(--text)]">{title}</h4>
        <span className="text-xs text-[var(--text-soft)]">{form.matches} matches</span>
      </div>
      <FormDots form={form.form_last_five} />
      <dl className="mt-3">
        <KeyValue label="W / D / L" value={`${form.wins} / ${form.draws} / ${form.losses}`} />
        <KeyValue label="Goals for / against" value={`${form.goals_for} / ${form.goals_against}`} />
        <KeyValue
          label="Home GF / GA avg"
          value={`${fmtAvg(form.home_goals_for_avg)} / ${fmtAvg(form.home_goals_against_avg)}`}
        />
        <KeyValue
          label="Away GF / GA avg"
          value={`${fmtAvg(form.away_goals_for_avg)} / ${fmtAvg(form.away_goals_against_avg)}`}
        />
        <KeyValue label="Clean sheets" value={String(form.clean_sheets)} />
        <KeyValue label="Failed to score" value={String(form.failed_to_score)} />
      </dl>
    </div>
  );
}

function BulletList({ items, empty }: { items: string[]; empty: string }) {
  if (!items.length) return <p className="text-sm text-[var(--text-soft)]">{empty}</p>;
  return (
    <ul className="list-inside list-disc space-y-1.5 text-sm leading-relaxed text-[var(--text-muted)]">
      {items.map((item, i) => (
        <li key={`${item}-${i}`}>{item}</li>
      ))}
    </ul>
  );
}

export default function FixtureAnalysisClient({ fixtureId }: { fixtureId: string }) {
  const [fixture, setFixture] = useState<FixtureView | null>(null);
  const [analysis, setAnalysis] = useState<MatchAnalysis | null>(null);
  const [selections, setSelections] = useState<SelectionCandidate[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  // Manual SportyBet odds state
  const [manualBookmaker, setManualBookmaker] = useState("SportyBet (Manual)");
  const [manualMarket, setManualMarket] = useState<Market>("1x2");
  const [manualSelection, setManualSelection] = useState<SelectionName>("home");
  const [manualOdds, setManualOdds] = useState("");
  const [savingOdds, setSavingOdds] = useState(false);
  const [oddsFeedback, setOddsFeedback] = useState("");

  const load = useCallback(async () => {
    if (!fixtureId) return;
    setState("loading");
    setError("");
    try {
      const [allFixtures, matchAnalysis] = await Promise.all([
        getFixtures(todayISO()),
        getAnalysis(fixtureId).catch((e: unknown) => {
          if (e instanceof ApiError && e.status === 404) return null;
          throw e;
        }),
      ]);
      const found = allFixtures.find((f) => f.id === fixtureId) ?? null;
      setFixture(found);
      setAnalysis(matchAnalysis);

      const dateStr = found ? found.kickoff_time.slice(0, 10) : todayISO();
      const selectionsForFixture = await getSelections({ date: dateStr, sort: "ev" });
      setSelections(
        selectionsForFixture.filter(
          (s) => s.fixture_id === fixtureId || s.fixture_label === found?.label,
        ),
      );
      setState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load match analysis");
      setState("error");
    }
  }, [fixtureId]);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      if (active) void load();
    }, 0);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [load]);

  const title = useMemo(
    () => fixture?.label ?? (analysis ? `Fixture ${analysis.fixture_id}` : "Match analysis"),
    [fixture, analysis],
  );

  const expectedTotal =
    analysis?.goal_expectancy !== null && analysis?.goal_expectancy !== undefined
      ? analysis.goal_expectancy.home + analysis.goal_expectancy.away
      : null;

  const groupedMarkets = useMemo(() => {
    const groups: { title: string; items: MarketProbabilityView[] }[] = [
      {
        title: "1X2 (Match Result)",
        items: (analysis?.market_probabilities ?? []).filter((m) => m.market === "1x2"),
      },
      {
        title: "Double Chance",
        items: (analysis?.market_probabilities ?? []).filter((m) => m.market === "double_chance"),
      },
      {
        title: "Over / Under Goals",
        items: (analysis?.market_probabilities ?? []).filter(
          (m) => m.market.startsWith("over_") || m.market.startsWith("under_"),
        ),
      },
      {
        title: "Draw No Bet",
        items: (analysis?.market_probabilities ?? []).filter((m) => m.market === "draw_no_bet"),
      },
    ];
    return groups.filter((g) => g.items.length > 0);
  }, [analysis]);

  const handleManualOddsSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const numeric = Number(manualOdds);
    if (!Number.isFinite(numeric) || numeric <= 1.0) {
      setOddsFeedback("Enter valid decimal odds greater than 1.00.");
      return;
    }
    setSavingOdds(true);
    setOddsFeedback("");
    try {
      await addManualOdds(fixtureId, {
        bookmaker: manualBookmaker.trim() || "SportyBet (Manual)",
        market: manualMarket,
        selection: manualSelection,
        decimal_odds: numeric,
      });
      setManualOdds("");
      setOddsFeedback("Odds saved and expected value recalculated.");
      await load();
    } catch (err) {
      setOddsFeedback(err instanceof Error ? err.message : "Failed to save odds");
    } finally {
      setSavingOdds(false);
    }
  };

  return (
    <>
      <PageHeader
        title={title}
        description={
          fixture
            ? `${fixture.competition_name} · ${fixture.country} · ${formatDate(fixture.kickoff_time)} ${formatTime(fixture.kickoff_time)}`
            : "Detailed form stats, Poisson probabilities across all four markets, and fair-odds evaluation."
        }
        action={
          <div className="flex items-center gap-3">
            <Link href="/fixtures" className="text-sm text-[var(--text-muted)] hover:text-[var(--text)]">
              ← Fixtures
            </Link>
            <Button variant="secondary" onClick={() => void load()} disabled={state === "loading"}>
              Refresh
            </Button>
          </div>
        }
      />

      {state === "loading" ? (
        <Card className="p-6">
          <LoadingState label="Loading match analysis..." />
        </Card>
      ) : state === "error" ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : !analysis ? (
        <Card className="p-6">
          <EmptyState
            title="No analysis available yet"
            description="Run daily sync from Today or Automation to analyse this fixture."
          />
        </Card>
      ) : (
        <div className="space-y-6">
          {analysis.status !== "analysed" ? (
            <div className="rounded-xl border border-[var(--border-strong)] bg-[var(--warn-soft)] px-5 py-4 text-sm text-[var(--warn)]">
              Analysis status: <strong className="capitalize">{analysis.status}</strong>
              {analysis.skip_reason ? ` — ${analysis.skip_reason}` : ""}
            </div>
          ) : null}

          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <StatCard
              label="Analysis status"
              value={analysis.status}
              tone={analysis.status === "analysed" ? "green" : "amber"}
            />
            <StatCard
              label="Expected goals"
              value={expectedTotal !== null ? expectedTotal.toFixed(2) : "—"}
              sub={
                analysis.goal_expectancy
                  ? `Model ${analysis.goal_expectancy.model_version}`
                  : "Skipped — missing stats"
              }
              tone="blue"
            />
            <StatCard
              label="Data complete"
              value={analysis.data_quality.complete ? "Yes" : "No"}
              sub={
                analysis.data_quality.missing_fields.length
                  ? analysis.data_quality.missing_fields.join(", ")
                  : "All required inputs present"
              }
              tone={analysis.data_quality.complete ? "green" : "amber"}
            />
            <StatCard
              label="Evaluated odds"
              value={String(selections.length)}
              sub="bookmaker markets checked"
            />
          </div>

          {/* All 4 v1 markets: Probabilities & Fair Odds */}
          <Section
            title="Model probabilities & fair odds (4 v1 markets)"
            description="Estimated probabilities from the Poisson score distribution alongside fair decimal odds and any matched bookmaker prices."
          >
            {groupedMarkets.length === 0 ? (
              <EmptyState
                title="No probabilities generated"
                description={
                  analysis.skip_reason ??
                  "Match was skipped because required historical statistics were missing (missing stats are never treated as zero)."
                }
              />
            ) : (
              <div className="grid gap-5 lg:grid-cols-2">
                {groupedMarkets.map((group) => (
                  <div
                    key={group.title}
                    className="rounded-xl border border-[var(--border)] bg-[var(--bg-panel-alt)] p-4"
                  >
                    <h3 className="mb-3 text-sm font-semibold text-[var(--text)]">{group.title}</h3>
                    <div className="space-y-3">
                      {group.items.map((item) => (
                        <div
                          key={`${item.market}-${item.selection}`}
                          className="rounded-lg border border-[var(--border)] bg-[var(--bg-panel)] px-3 py-2.5"
                        >
                          <ProbabilityBar
                            value={item.probability}
                            label={marketSelectionLabel(item.market, item.selection)}
                          />
                          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--text-muted)]">
                            <span>
                              Fair odds:{" "}
                              <strong className="mono text-[var(--text)]">
                                {formatOdds(item.fair_odds)}
                              </strong>
                            </span>
                            {item.bookmaker_odds !== null ? (
                              <span>
                                {item.bookmaker}:{" "}
                                <strong className="mono text-[var(--text)]">
                                  {formatOdds(item.bookmaker_odds)}
                                </strong>{" "}
                                ·{" "}
                                <span
                                  className={`mono font-semibold ${
                                    (item.expected_value ?? 0) >= 0
                                      ? "text-[var(--accent)]"
                                      : "text-[var(--danger)]"
                                  }`}
                                >
                                  EV {formatSignedPercent(item.expected_value ?? 0)}
                                </span>
                              </span>
                            ) : (
                              <span className="text-[var(--text-soft)]">No bookmaker odds yet</span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Section>

          {/* Manual SportyBet Odds Entry */}
          {analysis.status === "analysed" ? (
            <Section
              title="Compare SportyBet / manual odds"
              description="When SportyBet odds aren't fetched automatically, enter the price you see to check implied probability and EV (never mislabelled as another bookmaker)."
            >
              <form
                onSubmit={(e) => void handleManualOddsSubmit(e)}
                className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5"
              >
                <div>
                  <FieldLabel htmlFor="manual-bookmaker">Bookmaker label</FieldLabel>
                  <TextInput
                    id="manual-bookmaker"
                    value={manualBookmaker}
                    onChange={(e) => setManualBookmaker(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <FieldLabel htmlFor="manual-market">Market</FieldLabel>
                  <SelectInput
                    id="manual-market"
                    value={manualMarket}
                    onChange={(e) => {
                      const next = e.target.value as Market;
                      setManualMarket(next);
                      setManualSelection(SELECTIONS_BY_MARKET[next][0]);
                    }}
                  >
                    {V1_MARKETS.map((m) => (
                      <option key={m} value={m}>
                        {marketLabel(m)}
                      </option>
                    ))}
                  </SelectInput>
                </div>
                <div>
                  <FieldLabel htmlFor="manual-selection">Selection</FieldLabel>
                  <SelectInput
                    id="manual-selection"
                    value={manualSelection}
                    onChange={(e) => setManualSelection(e.target.value as SelectionName)}
                  >
                    {SELECTIONS_BY_MARKET[manualMarket].map((sel) => (
                      <option key={sel} value={sel}>
                        {marketSelectionLabel(manualMarket, sel)}
                      </option>
                    ))}
                  </SelectInput>
                </div>
                <div>
                  <FieldLabel htmlFor="manual-odds">Decimal odds</FieldLabel>
                  <TextInput
                    id="manual-odds"
                    type="number"
                    step="0.01"
                    min="1.01"
                    placeholder="e.g. 2.15"
                    value={manualOdds}
                    onChange={(e) => setManualOdds(e.target.value)}
                    required
                  />
                </div>
                <div className="flex items-end">
                  <Button type="submit" disabled={savingOdds} className="w-full">
                    {savingOdds ? "Saving…" : "Evaluate odds"}
                  </Button>
                </div>
              </form>
              {oddsFeedback ? (
                <p className="mt-3 text-xs text-[var(--accent)]">{oddsFeedback}</p>
              ) : null}
            </Section>
          ) : null}

          <div className="grid gap-6 xl:grid-cols-2">
            <Section title="Recent form & home/away splits" description="Historical inputs used for the estimate.">
              <div className="grid gap-4 sm:grid-cols-2">
                <FormPanel title={fixture?.home_team_name ?? "Home"} form={analysis.home_form} />
                <FormPanel title={fixture?.away_team_name ?? "Away"} form={analysis.away_form} />
              </div>
            </Section>

            <Section title="Head to head & expected goals" description="Prior meetings and Poisson xG output.">
              {analysis.goal_expectancy ? (
                <div className="mb-5 space-y-3">
                  <ProbabilityBar
                    value={expectedTotal && expectedTotal > 0 ? analysis.goal_expectancy.home / expectedTotal : 0}
                    label={`${fixture?.home_team_name ?? "Home"} expected goals: ${analysis.goal_expectancy.home.toFixed(2)}`}
                  />
                  <ProbabilityBar
                    value={expectedTotal && expectedTotal > 0 ? analysis.goal_expectancy.away / expectedTotal : 0}
                    label={`${fixture?.away_team_name ?? "Away"} expected goals: ${analysis.goal_expectancy.away.toFixed(2)}`}
                    tone="blue"
                  />
                </div>
              ) : null}
              {analysis.h2h && analysis.h2h.matches > 0 ? (
                <dl>
                  <KeyValue label="H2H matches" value={String(analysis.h2h.matches)} />
                  <KeyValue
                    label="Home / Draw / Away"
                    value={`${analysis.h2h.home_wins} / ${analysis.h2h.draws} / ${analysis.h2h.away_wins}`}
                  />
                  <KeyValue label="H2H avg goals" value={analysis.h2h.avg_goals.toFixed(2)} />
                  <KeyValue label="Over 2.5 frequency" value={formatPercent(analysis.h2h.over_2_5_frequency)} />
                </dl>
              ) : (
                <EmptyState title="No H2H data" description="No prior meetings were available for this matchup." />
              )}
            </Section>

            <Section title="Evidence & risks" description="Model transparency and unmodelled factors." className="xl:col-span-2">
              <div className="grid gap-6 sm:grid-cols-2">
                <div>
                  <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--accent)]">
                    Evidence
                  </h4>
                  <BulletList items={analysis.evidence} empty="No evidence notes recorded." />
                </div>
                <div>
                  <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[var(--danger)]">
                    Risks & limitations
                  </h4>
                  <BulletList items={analysis.risks} empty="No risk notes recorded." />
                </div>
              </div>
              <div className="mt-4 rounded-lg border border-[var(--border)] bg-[var(--bg-panel-alt)] px-4 py-3 text-xs text-[var(--text-muted)]">
                Provider: <strong className="text-[var(--text)]">{analysis.data_quality.provider}</strong> ·
                Retrieved {formatDateTime(analysis.data_quality.retrieved_at)}
                {analysis.data_quality.missing_fields.length
                  ? ` · Missing: ${analysis.data_quality.missing_fields.join(", ")}`
                  : ""}
              </div>
            </Section>
          </div>
        </div>
      )}
    </>
  );
}
