"use client";

import { useCallback, useEffect, useState } from "react";
import { getAnalytics } from "@/lib/api";
import { formatKobo, formatMoney, formatPercent, marketLabel } from "@/lib/format";
import type { AnalyticsSummary, Market, Period } from "@/lib/types";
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
  SelectInput,
  StatCard,
} from "@/components/ui";

type LoadState = "loading" | "ready" | "error";

const PERIODS: Period[] = ["day", "week", "month", "all"];

export default function PerformancePage() {
  const [period, setPeriod] = useState<Period>("month");
  const [data, setData] = useState<AnalyticsSummary | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setState("loading");
    setError("");
    try {
      setData(await getAnalytics(period));
      setState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load performance summary");
      setState("error");
    }
  }, [period]);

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

  const settledCount = data ? data.predictions_won + data.predictions_lost : 0;

  return (
    <>
      <PageHeader
        title="Performance"
        description="Honest track record of pre-kickoff predictions: accuracy, ROI, profit/loss, Brier score, and market breakdown."
        action={
          <div className="flex items-end gap-3">
            <div className="w-40">
              <FieldLabel htmlFor="perf-period">Period</FieldLabel>
              <SelectInput
                id="perf-period"
                value={period}
                onChange={(e) => setPeriod(e.target.value as Period)}
              >
                {PERIODS.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </SelectInput>
            </div>
            <Button variant="secondary" onClick={() => void load()} disabled={state === "loading"}>
              Refresh
            </Button>
          </div>
        }
      />

      {state === "loading" ? (
        <Card className="p-6">
          <LoadingState label="Loading performance metrics..." />
        </Card>
      ) : state === "error" ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : !data ? (
        <Card className="p-6">
          <EmptyState
            title="No settled predictions yet"
            description="No performance metrics are available yet."
          />
        </Card>
      ) : (
        <div className="space-y-6">
          {!data.sample_size_met ? (
            <div className="rounded-xl border border-[var(--border-strong)] bg-[var(--warn-soft)] px-4 py-3.5 text-sm text-[var(--warn)] sm:px-5">
              <strong>Low sample warning:</strong> {settledCount} of {data.min_sample_size} minimum
              settled predictions recorded. Do not treat small samples or short streaks as proof of
              profitability.
            </div>
          ) : null}

          {/* Individual Prediction Metrics (primary v1) */}
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
            <StatCard
              label="Settled predictions"
              value={String(settledCount)}
              sub={`${data.predictions_pending} pending · ${data.predictions_void} void`}
            />
            <StatCard
              label="Win rate"
              value={formatPercent(data.prediction_win_rate)}
              sub={`${data.predictions_won}W · ${data.predictions_lost}L`}
              tone="green"
            />
            <StatCard
              label="Net P/L"
              value={formatKobo(data.prediction_net_profit_kobo, true)}
              sub={`staked ${formatKobo(data.prediction_total_stakes_kobo)}`}
              tone={data.prediction_net_profit_kobo >= 0 ? "green" : "red"}
            />
            <StatCard
              label="ROI"
              value={formatPercent(data.prediction_roi)}
              sub={`returns ${formatKobo(data.prediction_total_returns_kobo)}`}
              tone={data.prediction_roi >= 0 ? "green" : "red"}
            />
            <StatCard
              label="Brier score"
              value={data.brier_score === null ? "—" : data.brier_score.toFixed(3)}
              sub="lower is better calibrated"
              tone="blue"
            />
            <StatCard
              label="Log loss"
              value={data.log_loss === null ? "—" : data.log_loss.toFixed(3)}
              sub="probability sharpness"
            />
          </div>

          {data.total_predictions === 0 && data.by_market.length === 0 ? (
            <Card className="p-6">
              <EmptyState
                title="No settled predictions yet"
                description="Once pre-kickoff predictions are logged and settled after full-time, accuracy, ROI, Brier score, and market breakdowns will appear here."
              />
            </Card>
          ) : (
            <div className="grid gap-6 xl:grid-cols-2">
              <Section
                title="Performance by market"
                description="Individual prediction count, wins, and ROI across each betting market."
              >
                {data.by_market.length === 0 ? (
                  <EmptyState
                    title="No settled market data"
                    description="Market breakdown populates once predictions settle."
                  />
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Market</th>
                          <th>Settled</th>
                          <th>Wins</th>
                          <th>ROI</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.by_market.map((m) => (
                          <tr key={m.market}>
                            <td className="font-medium text-[var(--text)]">
                              {marketLabel(m.market as Market)}
                            </td>
                            <td className="mono">{m.count}</td>
                            <td className="mono">{m.wins}</td>
                            <td
                              className={`mono font-semibold ${
                                m.roi >= 0 ? "text-[var(--accent)]" : "text-[var(--danger)]"
                              }`}
                            >
                              {m.roi > 0 ? `+${m.roi.toFixed(1)}%` : `${m.roi.toFixed(1)}%`}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </Section>

              <Section
                title="Probability calibration"
                description="Model estimated probability buckets vs observed actual outcome rate."
              >
                {data.calibration.length === 0 ? (
                  <EmptyState
                    title="No calibration buckets yet"
                    description="Calibration buckets appear as predictions settle."
                  />
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Bucket</th>
                          <th>Count</th>
                          <th>Est. avg</th>
                          <th>Observed</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.calibration.map((c) => (
                          <tr key={c.bucket}>
                            <td className="mono font-medium text-[var(--text)]">{c.bucket}</td>
                            <td className="mono">{c.count}</td>
                            <td className="mono text-[var(--info)]">
                              {formatPercent(c.average_estimated)}
                            </td>
                            <td className="mono text-[var(--accent)]">
                              {formatPercent(c.actual_rate)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </Section>

              <Section
                title="Performance by competition"
                description="Breakdown across supported leagues."
                className="xl:col-span-2"
              >
                {data.by_league.length === 0 ? (
                  <EmptyState
                    title="No competition breakdown yet"
                    description="Competition metrics appear after matches settle."
                  />
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Competition</th>
                          <th>Settled</th>
                          <th>Wins</th>
                          <th>ROI</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.by_league.map((l) => (
                          <tr key={l.competition}>
                            <td className="font-medium text-[var(--text)]">{l.competition}</td>
                            <td className="mono">{l.count}</td>
                            <td className="mono">{l.wins}</td>
                            <td
                              className={`mono font-semibold ${
                                l.roi >= 0 ? "text-[var(--accent)]" : "text-[var(--danger)]"
                              }`}
                            >
                              {l.roi > 0 ? `+${l.roi.toFixed(1)}%` : `${l.roi.toFixed(1)}%`}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </Section>
            </div>
          )}

          {/* Strictly separate accumulator tracking (if any accumulators were logged) */}
          {data.total_accumulators > 0 ? (
            <Section
              title="Accumulator tracking (separate)"
              description="Tracked strictly separately from individual match predictions."
              action={<Badge tone="blue">Separate ledger</Badge>}
            >
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <StatCard label="Accumulators" value={String(data.total_accumulators)} />
                <StatCard label="Acca win rate" value={formatPercent(data.win_rate)} />
                <StatCard label="Acca net P/L" value={formatMoney(data.net_profit)} />
                <StatCard label="Acca ROI" value={formatPercent(data.roi)} />
              </div>
            </Section>
          ) : null}
        </div>
      )}
    </>
  );
}
