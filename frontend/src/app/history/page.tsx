"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { clearSandboxPredictions, getPredictions } from "@/lib/api";
import {
  formatDate,
  formatDateTime,
  formatKobo,
  formatOdds,
  formatPercent,
  marketSelectionLabel,
  statusBadgeTone,
} from "@/lib/format";
import type { Market, PredictionRecord, ResultStatus } from "@/lib/types";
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

type LoadState = "loading" | "ready" | "error";

const RESULT_OPTIONS: ResultStatus[] = ["pending", "won", "lost", "void", "postponed", "abandoned"];
const MARKET_OPTIONS: Market[] = [
  "1x2",
  "double_chance",
  "over_1_5",
  "over_2_5",
  "over_3_5",
  "under_2_5",
  "under_3_5",
  "draw_no_bet",
];

export default function HistoryPage() {
  const [date, setDate] = useState("");
  const [result, setResult] = useState<ResultStatus | "">("");
  const [market, setMarket] = useState<Market | "">("");
  const [modelVersion, setModelVersion] = useState("");
  const [competition, setCompetition] = useState("all");
  const [rows, setRows] = useState<PredictionRecord[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [clearing, setClearing] = useState(false);

  const load = useCallback(async () => {
    setState("loading");
    setError("");
    try {
      setRows(
        await getPredictions({
          date: date || undefined,
          result: result || undefined,
          market: market || undefined,
          model_version: modelVersion.trim() || undefined,
        }),
      );
      setState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load prediction history");
      setState("error");
    }
  }, [date, result, market, modelVersion]);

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

  const competitions = useMemo(
    () => Array.from(new Set(rows.map((r) => r.competition_name))).sort(),
    [rows],
  );

  const filtered = useMemo(
    () => rows.filter((r) => competition === "all" || r.competition_name === competition),
    [rows, competition],
  );

  const won = filtered.filter((r) => r.result_status === "won").length;
  const lost = filtered.filter((r) => r.result_status === "lost").length;
  const pending = filtered.filter((r) => r.result_status === "pending").length;
  const settled = won + lost;
  const hitRate = settled > 0 ? won / settled : 0;
  const hasSandbox = rows.some((r) => r.is_sandbox);

  const onClearSandbox = async () => {
    setClearing(true);
    try {
      await clearSandboxPredictions();
      await load();
    } finally {
      setClearing(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Prediction history"
        description="Immutable pre-kickoff prediction ledger. Every win, loss, and void result is preserved with original odds and model version."
        action={
          <div className="flex flex-wrap gap-2">
            {hasSandbox ? (
              <Button variant="danger" onClick={() => void onClearSandbox()} disabled={clearing}>
                {clearing ? "Clearing…" : "Clear sandbox rows"}
              </Button>
            ) : null}
            <Button variant="secondary" onClick={() => void load()} disabled={state === "loading"}>
              Refresh
            </Button>
          </div>
        }
      />

      <div className="mb-6 grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard label="Logged" value={String(filtered.length)} sub="pre-kickoff snapshots" />
        <StatCard label="Won" value={String(won)} tone="green" />
        <StatCard label="Lost" value={String(lost)} sub="preserved for honesty" tone="red" />
        <StatCard
          label="Pending"
          value={String(pending)}
          sub={settled > 0 ? `settled hit rate ${formatPercent(hitRate)}` : "awaiting full-time"}
          tone="amber"
        />
      </div>

      <Card className="mb-5">
        <div className="grid gap-4 px-4 py-4 sm:grid-cols-2 sm:px-5 lg:grid-cols-3 xl:grid-cols-5">
          <div>
            <FieldLabel htmlFor="hist-date">Date</FieldLabel>
            <TextInput id="hist-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </div>
          <div>
            <FieldLabel htmlFor="hist-result">Result</FieldLabel>
            <SelectInput id="hist-result" value={result} onChange={(e) => setResult(e.target.value as ResultStatus | "")}>
              <option value="">All results</option>
              {RESULT_OPTIONS.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </SelectInput>
          </div>
          <div>
            <FieldLabel htmlFor="hist-market">Market</FieldLabel>
            <SelectInput id="hist-market" value={market} onChange={(e) => setMarket(e.target.value as Market | "")}>
              <option value="">All markets</option>
              {MARKET_OPTIONS.map((m) => (
                <option key={m} value={m}>
                  {m.replaceAll("_", " ")}
                </option>
              ))}
            </SelectInput>
          </div>
          <div>
            <FieldLabel htmlFor="hist-model">Model version</FieldLabel>
            <TextInput
              id="hist-model"
              placeholder="e.g. poisson-v1"
              value={modelVersion}
              onChange={(e) => setModelVersion(e.target.value)}
            />
          </div>
          <div>
            <FieldLabel htmlFor="hist-competition">Competition</FieldLabel>
            <SelectInput id="hist-competition" value={competition} onChange={(e) => setCompetition(e.target.value)}>
              <option value="all">All competitions</option>
              {competitions.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </SelectInput>
          </div>
        </div>
      </Card>

      {state === "loading" ? (
        <Card className="p-6">
          <LoadingState label="Loading prediction history..." />
        </Card>
      ) : state === "error" ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : filtered.length === 0 ? (
        <Card className="p-6">
          <EmptyState
            title="No logged predictions yet"
            description={
              rows.length === 0
                ? "Run daily sync before kickoff to log qualifying pre-kickoff predictions."
                : "No records match the current filters."
            }
          />
        </Card>
      ) : (
        <>
          {/* Mobile stacked cards */}
          <div className="space-y-3 md:hidden">
            {filtered.map((r) => (
              <Card key={r.id} className="p-4">
                <div className="flex items-center justify-between gap-2 text-xs text-[var(--text-soft)]">
                  <span className="truncate">{r.competition_name}</span>
                  <Badge tone={statusBadgeTone(r.result_status)}>{r.result_status}</Badge>
                </div>
                <Link
                  href={`/fixtures/${r.fixture_id}`}
                  className="mt-1.5 block text-sm font-semibold text-[var(--text)] hover:text-[var(--accent)]"
                >
                  {r.fixture_label}
                </Link>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm">
                  <span className="font-medium text-[var(--accent)]">
                    {marketSelectionLabel(r.market, r.selection)}
                  </span>
                  <span className="mono text-[var(--text)]">
                    {r.bookmaker} @ {formatOdds(r.odds)}
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--text-muted)]">
                  <span>
                    Model {formatPercent(r.estimated_probability)} · Fair {formatOdds(r.fair_odds)}
                  </span>
                  <span className="mono">
                    {r.final_home_score !== null && r.final_away_score !== null
                      ? `FT ${r.final_home_score}–${r.final_away_score}`
                      : "Pending FT"}
                    {r.profit_loss_kobo !== null ? ` · ${formatKobo(r.profit_loss_kobo, true)}` : ""}
                  </span>
                </div>
                <p className="mt-2 text-[11px] text-[var(--text-soft)]">
                  Locked {formatDateTime(r.predicted_at)} · {r.model_version}
                  {r.is_sandbox ? " · sandbox" : ""}
                </p>
              </Card>
            ))}
          </div>

          {/* Desktop compact table */}
          <Card className="table-wrap hidden md:block">
            <table>
              <thead>
                <tr>
                  <th>Locked pre-kickoff</th>
                  <th>Fixture</th>
                  <th>Selection</th>
                  <th>Source & odds</th>
                  <th>Model prob</th>
                  <th>Score</th>
                  <th>P/L</th>
                  <th>Model</th>
                  <th>Result</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((r) => (
                  <tr key={r.id}>
                    <td className="whitespace-nowrap">
                      <div className="mono text-[var(--text-muted)]">{formatDate(r.prediction_date)}</div>
                      <div className="text-xs text-[var(--text-soft)]">{formatDateTime(r.predicted_at)}</div>
                    </td>
                    <td>
                      <Link
                        href={`/fixtures/${r.fixture_id}`}
                        className="font-medium text-[var(--text)] hover:text-[var(--accent)] hover:underline"
                      >
                        {r.fixture_label}
                      </Link>
                      <div className="text-xs text-[var(--text-soft)]">{r.competition_name}</div>
                    </td>
                    <td className="font-medium text-[var(--text)]">
                      {marketSelectionLabel(r.market, r.selection)}
                    </td>
                    <td>
                      <div className="mono text-[var(--text)]">
                        {formatOdds(r.odds)} <span className="text-xs text-[var(--text-soft)]">({r.bookmaker})</span>
                      </div>
                      <div className="text-xs text-[var(--text-soft)]">Fair {formatOdds(r.fair_odds)}</div>
                    </td>
                    <td className="mono text-[var(--accent)]">{formatPercent(r.estimated_probability)}</td>
                    <td className="mono text-[var(--text-muted)]">
                      {r.final_home_score !== null && r.final_away_score !== null
                        ? `${r.final_home_score}–${r.final_away_score}`
                        : "—"}
                    </td>
                    <td
                      className={`mono ${
                        (r.profit_loss_kobo ?? 0) > 0
                          ? "text-[var(--accent)]"
                          : (r.profit_loss_kobo ?? 0) < 0
                            ? "text-[var(--danger)]"
                            : "text-[var(--text-muted)]"
                      }`}
                    >
                      {r.profit_loss_kobo !== null ? formatKobo(r.profit_loss_kobo, true) : "—"}
                    </td>
                    <td className="mono text-xs text-[var(--text-muted)]">{r.model_version}</td>
                    <td>
                      <Badge tone={statusBadgeTone(r.result_status)}>{r.result_status}</Badge>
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
