"use client";

import { useCallback, useEffect, useState } from "react";
import {
  getAutomationRuns,
  runAutomationPipeline,
  settlePendingPredictions,
  todayISO,
} from "@/lib/api";
import { formatDate, formatDateTime, statusBadgeTone } from "@/lib/format";
import type { AutomationRunRecord, SettlementSummary } from "@/lib/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  FieldLabel,
  LoadingState,
  PageHeader,
  TextInput,
} from "@/components/ui";

type LoadState = "loading" | "ready" | "error";

export default function AutomationPage() {
  const [date, setDate] = useState(todayISO());
  const [runs, setRuns] = useState<AutomationRunRecord[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [runningPipeline, setRunningPipeline] = useState(false);
  const [settling, setSettling] = useState(false);
  const [feedback, setFeedback] = useState("");

  const load = useCallback(async () => {
    setState("loading");
    setError("");
    try {
      setRuns(await getAutomationRuns(30));
      setState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load automation logs");
      setState("error");
    }
  }, []);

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

  const onRunPipeline = async () => {
    setRunningPipeline(true);
    setFeedback("");
    setError("");
    try {
      const res = await runAutomationPipeline(date);
      setFeedback(
        `Sync complete for ${res.date}: ${res.fixtures_retrieved} fetched, ${res.fixtures_analysed} analysed, ${res.fixtures_skipped} skipped, ${res.predictions_logged} logged, ${res.predictions_settled} settled.`,
      );
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Daily sync failed");
    } finally {
      setRunningPipeline(false);
    }
  };

  const onSettle = async () => {
    setSettling(true);
    setFeedback("");
    setError("");
    try {
      const res: SettlementSummary = await settlePendingPredictions();
      setFeedback(
        `Settlement checked ${res.checked} pending predictions: ${res.settled} settled (${res.won} won, ${res.lost} lost, ${res.void} void), ${res.still_pending} still pending.`,
      );
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Settlement run failed");
    } finally {
      setSettling(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Automation & Data Runs"
        description="Scheduled and manual pipeline runs for fixture collection, analysis, pre-kickoff prediction logging, and result settlement."
        action={
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
            <div>
              <FieldLabel htmlFor="auto-date">Target date</FieldLabel>
              <TextInput
                id="auto-date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="sm:w-44"
              />
            </div>
            <Button onClick={() => void onRunPipeline()} disabled={runningPipeline || settling}>
              {runningPipeline ? "Running…" : "Run daily sync"}
            </Button>
            <Button variant="secondary" onClick={() => void onSettle()} disabled={runningPipeline || settling}>
              {settling ? "Settling…" : "Settle completed"}
            </Button>
          </div>
        }
      />

      {feedback ? (
        <div className="mb-5 rounded-xl border border-[rgba(61,214,140,0.3)] bg-[var(--accent-soft)] px-4 py-3 text-sm text-[var(--accent)]">
          {feedback}
        </div>
      ) : null}

      {error ? (
        <div className="mb-5">
          <ErrorState message={error} onRetry={() => void load()} />
        </div>
      ) : null}

      {state === "loading" ? (
        <Card className="p-6">
          <LoadingState label="Loading automation runs..." />
        </Card>
      ) : runs.length === 0 ? (
        <Card className="p-6">
          <EmptyState
            title="No automation runs recorded yet"
            description="Trigger a daily sync above or configure the scheduled workflow to see run history here."
          />
        </Card>
      ) : (
        <>
          {/* Mobile stacked cards */}
          <div className="space-y-3 md:hidden">
            {runs.map((r) => (
              <Card key={r.id} className="p-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold capitalize text-[var(--text)]">
                    {r.job_type.replaceAll("_", " ")}
                  </span>
                  <Badge tone={statusBadgeTone(r.status)}>{r.status}</Badge>
                </div>
                <p className="mt-1 text-xs text-[var(--text-muted)]">
                  Target: {formatDate(r.target_date)} · Started {formatDateTime(r.started_at)}
                </p>
                <div className="mt-2.5 grid grid-cols-3 gap-2 text-xs text-[var(--text-muted)]">
                  <span>Fetched: <strong className="mono text-[var(--text)]">{r.fixtures_fetched}</strong></span>
                  <span>Analysed: <strong className="mono text-[var(--text)]">{r.fixtures_analysed}</strong></span>
                  <span>Skipped: <strong className="mono text-[var(--text)]">{r.fixtures_skipped}</strong></span>
                  <span>Logged: <strong className="mono text-[var(--text)]">{r.predictions_logged}</strong></span>
                  <span>Settled: <strong className="mono text-[var(--text)]">{r.predictions_settled}</strong></span>
                </div>
                {r.error_summary ? (
                  <p className="mt-2 text-xs text-[var(--danger)]">{r.error_summary}</p>
                ) : null}
              </Card>
            ))}
          </div>

          {/* Desktop compact table */}
          <Card className="table-wrap hidden md:block">
            <table>
              <thead>
                <tr>
                  <th>Started</th>
                  <th>Job</th>
                  <th>Target date</th>
                  <th>Fetched</th>
                  <th>Analysed</th>
                  <th>Skipped</th>
                  <th>Logged</th>
                  <th>Settled</th>
                  <th>Status</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td className="mono whitespace-nowrap text-[var(--text-muted)]">
                      {formatDateTime(r.started_at)}
                    </td>
                    <td className="capitalize text-[var(--text)]">{r.job_type.replaceAll("_", " ")}</td>
                    <td className="mono text-[var(--text-muted)]">{formatDate(r.target_date)}</td>
                    <td className="mono">{r.fixtures_fetched}</td>
                    <td className="mono">{r.fixtures_analysed}</td>
                    <td className="mono">{r.fixtures_skipped}</td>
                    <td className="mono text-[var(--accent)]">{r.predictions_logged}</td>
                    <td className="mono text-[var(--info)]">{r.predictions_settled}</td>
                    <td>
                      <Badge tone={statusBadgeTone(r.status)}>{r.status}</Badge>
                    </td>
                    <td className="max-w-xs truncate text-xs text-[var(--danger)]">
                      {r.error_summary ?? "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </>
      )}
    </>
  );
}
