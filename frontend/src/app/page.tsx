"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  getAnalytics,
  getAutomationRuns,
  getFixtures,
  getSelections,
  runAutomationPipeline,
  todayISO,
} from "@/lib/api";
import {
  formatDateTime,
  formatKobo,
  formatOdds,
  formatPercent,
  formatSignedPercent,
  formatTime,
  marketSelectionLabel,
  statusBadgeTone,
} from "@/lib/format";
import type {
  AnalysisRunResult,
  AnalyticsSummary,
  AutomationRunRecord,
  FixtureView,
  SelectionCandidate,
} from "@/lib/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  FieldLabel,
  LoadingState,
  PageHeader,
  Section,
  StatCard,
  TextInput,
} from "@/components/ui";

type LoadState = "loading" | "ready" | "error";

export default function DashboardPage() {
  const [date, setDate] = useState<string>(todayISO());
  const [fixtures, setFixtures] = useState<FixtureView[]>([]);
  const [selections, setSelections] = useState<SelectionCandidate[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [latestRun, setLatestRun] = useState<AutomationRunRecord | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const [runResult, setRunResult] = useState<AnalysisRunResult | null>(null);
  const [runError, setRunError] = useState("");

  const load = useCallback(async () => {
    setState("loading");
    setError("");
    try {
      const [f, s, m, runs] = await Promise.all([
        getFixtures(date),
        getSelections({ date, sort: "ev" }),
        getAnalytics("month"),
        getAutomationRuns(1),
      ]);
      setFixtures(f);
      setSelections(s);
      setAnalytics(m);
      setLatestRun(runs[0] ?? null);
      setState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load today's overview");
      setState("error");
    }
  }, [date]);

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

  const onRun = async () => {
    setRunning(true);
    setRunError("");
    setRunResult(null);
    try {
      const result = await runAutomationPipeline(date);
      setRunResult(result);
      await load();
    } catch (e) {
      setRunError(e instanceof Error ? e.message : "Daily sync failed");
    } finally {
      setRunning(false);
    }
  };

  const analysedCount = fixtures.filter((f) => f.analysis_status === "analysed").length;
  const skippedCount = fixtures.filter((f) => f.analysis_status === "skipped").length;
  const qualifying = selections.filter((s) => s.status === "qualified");

  return (
    <>
      <PageHeader
        title="Today's Overview"
        description="Automated fixture research, Poisson probabilities, fair-odds comparisons, and pre-kickoff prediction logging."
        action={
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
            <div>
              <FieldLabel htmlFor="overview-date">Date</FieldLabel>
              <TextInput
                id="overview-date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="sm:w-44"
              />
            </div>
            <Button onClick={() => void onRun()} disabled={running || !date}>
              {running ? "Syncing…" : "Run daily sync"}
            </Button>
          </div>
        }
      />

      {runError ? (
        <div className="mb-5">
          <ErrorState title="Sync failed" message={runError} />
        </div>
      ) : null}

      {runResult ? (
        <div className="mb-5 rounded-xl border border-[var(--border)] bg-[var(--bg-panel)] px-4 py-3.5 sm:px-5">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-wrap items-center gap-2.5">
              <Badge tone={runResult.qualifying_selections > 0 ? "green" : "amber"}>
                {runResult.qualifying_selections > 0
                  ? `${runResult.qualifying_selections} qualifying`
                  : "No qualifying selections"}
              </Badge>
              <span className="text-sm text-[var(--text-muted)]">
                {runResult.fixtures_retrieved} fetched · {runResult.fixtures_analysed} analysed ·{" "}
                {runResult.fixtures_skipped} skipped · {runResult.predictions_logged} logged ·{" "}
                {runResult.predictions_settled} settled
              </span>
            </div>
            <button
              type="button"
              onClick={() => setRunResult(null)}
              className="self-start text-xs text-[var(--text-soft)] hover:text-[var(--text)] sm:self-auto"
            >
              Dismiss
            </button>
          </div>
        </div>
      ) : null}

      {state === "loading" ? (
        <Card className="p-6">
          <LoadingState label="Loading today's overview..." />
        </Card>
      ) : state === "error" ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <StatCard label="Fixtures" value={String(fixtures.length)} sub={date} />
            <StatCard
              label="Analysed"
              value={String(analysedCount)}
              sub={`${skippedCount} skipped`}
              tone="blue"
            />
            <StatCard
              label="Qualifying"
              value={String(qualifying.length)}
              sub="passed EV & confidence"
              tone={qualifying.length > 0 ? "green" : "amber"}
            />
            <StatCard
              label="Monthly ROI"
              value={analytics ? formatPercent(analytics.prediction_roi) : "—"}
              sub={
                analytics
                  ? `${formatKobo(analytics.prediction_net_profit_kobo, true)} (${analytics.predictions_won}W-${analytics.predictions_lost}L)`
                  : "no settled data"
              }
              tone={analytics && analytics.prediction_roi >= 0 ? "green" : "red"}
            />
            <StatCard
              label="Latest Sync"
              value={latestRun ? latestRun.status : "None"}
              sub={latestRun ? formatDateTime(latestRun.started_at) : "Run sync to log"}
              tone={
                latestRun?.status === "success"
                  ? "green"
                  : latestRun?.status === "failed"
                    ? "red"
                    : "amber"
              }
            />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.35fr_1fr]">
            <Section
              title="Qualifying opportunities"
              description="Selections that cleared minimum probability, confidence, and expected value thresholds. Never forced."
              action={
                <Link href="/history" className="text-sm font-medium text-[var(--accent)] hover:underline">
                  Prediction ledger →
                </Link>
              }
            >
              {qualifying.length === 0 ? (
                <EmptyState
                  title="No qualifying selections today"
                  description="Either no fixtures have been analysed yet, or available odds did not clear the model's probability and EV thresholds."
                />
              ) : (
                <>
                  {/* Mobile stacked cards */}
                  <div className="space-y-3 md:hidden">
                    {qualifying.map((s) => (
                      <Link
                        key={s.id}
                        href={`/fixtures/${s.fixture_id}`}
                        className="block rounded-xl border border-[var(--border)] bg-[var(--bg-panel-alt)] p-4 hover:border-[var(--border-strong)]"
                      >
                        <div className="flex items-center justify-between gap-2 text-xs text-[var(--text-soft)]">
                          <span>{s.competition_name}</span>
                          <span className="mono">{formatTime(s.kickoff_time)}</span>
                        </div>
                        <p className="mt-1 text-sm font-semibold text-[var(--text)]">{s.fixture_label}</p>
                        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                          <span className="text-sm font-medium text-[var(--accent)]">
                            {marketSelectionLabel(s.market, s.selection)}
                          </span>
                          <Badge tone="green">EV {formatSignedPercent(s.expected_value)}</Badge>
                        </div>
                        <div className="mt-2 flex items-center justify-between text-xs text-[var(--text-muted)]">
                          <span>
                            {s.bookmaker} @ <strong className="mono text-[var(--text)]">{formatOdds(s.odds)}</strong>
                          </span>
                          <span className="mono">Model {formatPercent(s.estimated_probability)}</span>
                        </div>
                      </Link>
                    ))}
                  </div>

                  {/* Desktop table */}
                  <div className="table-wrap hidden md:block">
                    <table>
                      <thead>
                        <tr>
                          <th>Fixture</th>
                          <th>Selection</th>
                          <th>Source</th>
                          <th>Odds</th>
                          <th>Model prob</th>
                          <th>EV</th>
                        </tr>
                      </thead>
                      <tbody>
                        {qualifying.map((s) => (
                          <tr key={s.id}>
                            <td>
                              <Link
                                href={`/fixtures/${s.fixture_id}`}
                                className="font-medium text-[var(--text)] hover:text-[var(--accent)] hover:underline"
                              >
                                {s.fixture_label}
                              </Link>
                              <div className="text-xs text-[var(--text-soft)]">{s.competition_name}</div>
                            </td>
                            <td className="font-medium text-[var(--text)]">
                              {marketSelectionLabel(s.market, s.selection)}
                            </td>
                            <td className="text-[var(--text-muted)]">{s.bookmaker}</td>
                            <td className="mono">{formatOdds(s.odds)}</td>
                            <td className="mono text-[var(--accent)]">
                              {formatPercent(s.estimated_probability)}
                            </td>
                            <td className="mono font-medium text-[var(--accent)]">
                              {formatSignedPercent(s.expected_value)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </Section>

            <Section
              title="Today's fixtures"
              description="Tap any fixture to inspect Poisson probabilities across all four v1 markets."
              action={
                <Link href="/fixtures" className="text-sm font-medium text-[var(--accent)] hover:underline">
                  All fixtures →
                </Link>
              }
            >
              {fixtures.length === 0 ? (
                <EmptyState
                  title="No supported fixtures scheduled today"
                  description="Try another date or run daily sync to check for upcoming fixtures."
                />
              ) : (
                <div className="space-y-2.5">
                  {fixtures.slice(0, 6).map((f) => (
                    <Link
                      key={f.id}
                      href={`/fixtures/${f.id}`}
                      className="flex items-center justify-between gap-3 rounded-lg border border-[var(--border)] bg-[var(--bg-panel-alt)] px-3.5 py-3 hover:border-[var(--border-strong)]"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-[var(--text)]">{f.label}</p>
                        <p className="truncate text-xs text-[var(--text-soft)]">
                          {f.competition_name} · {formatTime(f.kickoff_time)}
                        </p>
                        {f.skip_reason ? (
                          <p className="mt-1 truncate text-[11px] text-[var(--warn)]">{f.skip_reason}</p>
                        ) : null}
                      </div>
                      <Badge tone={statusBadgeTone(f.analysis_status)}>{f.analysis_status}</Badge>
                    </Link>
                  ))}
                </div>
              )}
            </Section>
          </div>
        </div>
      )}
    </>
  );
}
