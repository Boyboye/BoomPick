"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { getSelections, todayISO } from "@/lib/api";
import {
  formatDateTime,
  formatOdds,
  formatPercent,
  marketSelectionLabel,
  statusBadgeTone,
} from "@/lib/format";
import type { SelectionCandidate } from "@/lib/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  FieldLabel,
  LoadingState,
  PageHeader,
  SelectInput,
  StatCard,
  TextInput,
} from "@/components/ui";

type Sort = "ev" | "probability" | "confidence";
type StatusFilter = "all" | "qualified" | "rejected";
type LoadState = "loading" | "ready" | "error";

export default function ShortlistPage() {
  const [date, setDate] = useState(todayISO());
  const [sort, setSort] = useState<Sort>("ev");
  const [status, setStatus] = useState<StatusFilter>("all");
  const [rows, setRows] = useState<SelectionCandidate[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    await Promise.resolve();
    setState("loading");
    setError("");
    try {
      setRows(await getSelections({ date, sort }));
      setState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load shortlist");
      setState("error");
    }
  }, [date, sort]);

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

  const filtered = useMemo(
    () => rows.filter((s) => status === "all" || s.status === status),
    [rows, status],
  );

  const qualified = rows.filter((s) => s.status === "qualified");
  const positiveEv = qualified.filter((s) => s.expected_value > 0);
  const avgConfidence = qualified.length
    ? qualified.reduce((acc, s) => acc + s.confidence, 0) / qualified.length
    : 0;

  return (
    <>
      <PageHeader
        title="Shortlist"
        description="Candidate selections with model probability, implied probability and expected value."
        action={
          <div className="flex flex-wrap items-end gap-3">
            <div>
              <FieldLabel htmlFor="shortlist-date">Date</FieldLabel>
              <TextInput id="shortlist-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} className="w-44" />
            </div>
            <div>
              <FieldLabel htmlFor="shortlist-sort">Sort by</FieldLabel>
              <SelectInput id="shortlist-sort" value={sort} onChange={(e) => setSort(e.target.value as Sort)} className="w-44">
                <option value="ev">Expected value</option>
                <option value="probability">Estimated probability</option>
                <option value="confidence">Confidence</option>
              </SelectInput>
            </div>
            <Button variant="secondary" onClick={() => void load()} disabled={state === "loading"}>Refresh</Button>
          </div>
        }
      />

      <div className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard label="Candidates" value={String(rows.length)} sub={`on ${date}`} />
        <StatCard label="Qualified" value={String(qualified.length)} sub="passed all filters" tone="green" />
        <StatCard label="Positive EV" value={String(positiveEv.length)} sub="among qualified" tone="blue" />
        <StatCard label="Avg. confidence" value={formatPercent(avgConfidence)} sub="qualified selections" />
      </div>

      <Card className="mb-5 px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="w-full sm:w-56">
            <FieldLabel htmlFor="shortlist-status">Status filter</FieldLabel>
            <SelectInput id="shortlist-status" value={status} onChange={(e) => setStatus(e.target.value as StatusFilter)}>
              <option value="all">All statuses</option>
              <option value="qualified">Qualified</option>
              <option value="rejected">Rejected</option>
            </SelectInput>
          </div>
          <p className="text-xs text-[var(--text-soft)]">
            Showing <span className="font-semibold text-[var(--text)]">{filtered.length}</span> of {rows.length}
          </p>
        </div>
      </Card>

      {state === "loading" ? (
        <Card className="p-6"><LoadingState label="Loading shortlist..." /></Card>
      ) : state === "error" ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : filtered.length === 0 ? (
        <Card className="p-6">
          <EmptyState
            title="No selections found"
            description={
              rows.length === 0
                ? "No selection candidates were returned for this date. Run an analysis from the dashboard first."
                : "No selections match the current status filter."
            }
          />
        </Card>
      ) : (
        <Card className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Fixture</th>
                <th>Market / selection</th>
                <th>Kickoff</th>
                <th>Odds</th>
                <th>Est. prob</th>
                <th>Implied prob</th>
                <th>EV</th>
                <th>Confidence</th>
                <th>Status</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((s) => (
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
                  <td>
                    <div className="text-[var(--text)]">{marketSelectionLabel(s.market, s.selection)}</div>
                    <div className="text-xs text-[var(--text-soft)]">{s.bookmaker}</div>
                  </td>
                  <td className="mono whitespace-nowrap text-[var(--text-muted)]">{formatDateTime(s.kickoff_time)}</td>
                  <td className="mono">{formatOdds(s.odds)}</td>
                  <td className="mono text-[var(--accent)]">{formatPercent(s.estimated_probability)}</td>
                  <td className="mono text-[var(--text-muted)]">{formatPercent(s.implied_probability)}</td>
                  <td className={`mono font-medium ${s.expected_value >= 0 ? "text-[var(--accent)]" : "text-[var(--danger)]"}`}>
                    {formatPercent(s.expected_value)}
                  </td>
                  <td className="mono">{formatPercent(s.confidence)}</td>
                  <td><Badge tone={statusBadgeTone(s.status)}>{s.status}</Badge></td>
                  <td>
                    {s.reject_reasons.length > 0 ? (
                      <span className="text-xs text-[var(--danger)]" title={s.reject_reasons.join("; ")}>
                        {s.reject_reasons[0]}
                      </span>
                    ) : (
                      <span className="text-xs text-[var(--text-soft)]" title={s.evidence.join("; ")}>
                        {s.evidence[0] ?? "—"}
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  );
}
