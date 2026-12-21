"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { getFixtures, todayISO } from "@/lib/api";
import { formatTime, statusBadgeTone } from "@/lib/format";
import type { AnalysisStatus, FixtureStatus, FixtureView } from "@/lib/types";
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
  TextInput,
} from "@/components/ui";

type LoadState = "loading" | "ready" | "error";

export default function FixturesPage() {
  const [date, setDate] = useState(todayISO());
  const [competition, setCompetition] = useState("all");
  const [status, setStatus] = useState<FixtureStatus | "all">("all");
  const [fixtures, setFixtures] = useState<FixtureView[]>([]);
  const [loadState, setLoadState] = useState<LoadState>("loading");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoadState("loading");
    setError("");
    try {
      setFixtures(await getFixtures(date));
      setLoadState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load fixtures");
      setLoadState("error");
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

  const competitions = useMemo(
    () => Array.from(new Set(fixtures.map((f) => f.competition_name))).sort(),
    [fixtures],
  );

  const filtered = useMemo(
    () =>
      fixtures.filter(
        (f) =>
          (competition === "all" || f.competition_name === competition) &&
          (status === "all" || f.status === status),
      ),
    [fixtures, competition, status],
  );

  const analysisTone = (s: AnalysisStatus) => statusBadgeTone(s);

  return (
    <>
      <PageHeader
        title="Fixtures"
        description="Upcoming and recent fixtures for supported competitions. Open any match for form stats, probabilities, and odds evaluation."
        action={
          <div className="flex flex-wrap items-end gap-3">
            <div>
              <FieldLabel htmlFor="fixture-date">Date</FieldLabel>
              <TextInput
                id="fixture-date"
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="w-44"
              />
            </div>
            <Button variant="secondary" onClick={() => void load()} disabled={loadState === "loading"}>
              Refresh
            </Button>
          </div>
        }
      />

      <Card className="mb-5">
        <div className="grid gap-4 px-4 py-4 sm:grid-cols-2 sm:px-5 lg:grid-cols-3">
          <div>
            <FieldLabel htmlFor="fixture-competition">Competition</FieldLabel>
            <SelectInput
              id="fixture-competition"
              value={competition}
              onChange={(e) => setCompetition(e.target.value)}
            >
              <option value="all">All competitions</option>
              {competitions.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </SelectInput>
          </div>
          <div>
            <FieldLabel htmlFor="fixture-status">Fixture status</FieldLabel>
            <SelectInput
              id="fixture-status"
              value={status}
              onChange={(e) => setStatus(e.target.value as FixtureStatus | "all")}
            >
              <option value="all">All statuses</option>
              <option value="scheduled">Scheduled</option>
              <option value="live">Live</option>
              <option value="finished">Finished</option>
              <option value="postponed">Postponed</option>
              <option value="cancelled">Cancelled</option>
            </SelectInput>
          </div>
          <div className="flex items-end">
            <p className="text-xs text-[var(--text-soft)]">
              Showing <span className="font-semibold text-[var(--text)]">{filtered.length}</span> of{" "}
              {fixtures.length} fixtures
            </p>
          </div>
        </div>
      </Card>

      {loadState === "loading" ? (
        <Card className="p-6">
          <LoadingState label="Loading fixtures..." />
        </Card>
      ) : loadState === "error" ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : filtered.length === 0 ? (
        <Card className="p-6">
          <EmptyState
            title="No supported fixtures scheduled"
            description={
              fixtures.length === 0
                ? "No fixtures were returned for this date. Try another date or run daily sync from Today."
                : "No fixtures match the current filters."
            }
          />
        </Card>
      ) : (
        <>
          {/* Mobile stacked cards */}
          <div className="space-y-3 md:hidden">
            {filtered.map((f) => (
              <Link
                key={f.id}
                href={`/fixtures/${f.id}`}
                className="block rounded-xl border border-[var(--border)] bg-[var(--bg-panel)] p-4 hover:border-[var(--border-strong)]"
              >
                <div className="flex items-center justify-between gap-2 text-xs text-[var(--text-muted)]">
                  <span className="truncate">{f.competition_name}</span>
                  <span className="mono shrink-0">{formatTime(f.kickoff_time)}</span>
                </div>
                <p className="mt-1.5 text-base font-semibold text-[var(--text)]">
                  {f.home_team_name} vs {f.away_team_name}
                </p>
                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge tone={statusBadgeTone(f.status)}>{f.status}</Badge>
                    <Badge tone={analysisTone(f.analysis_status)}>{f.analysis_status}</Badge>
                  </div>
                  {f.home_score !== null && f.away_score !== null ? (
                    <span className="mono text-sm font-semibold text-[var(--text)]">
                      {f.home_score}–{f.away_score}
                    </span>
                  ) : (
                    <span className="text-xs font-medium text-[var(--accent)]">View analysis →</span>
                  )}
                </div>
                {f.skip_reason ? (
                  <p className="mt-2 text-xs text-[var(--warn)]">{f.skip_reason}</p>
                ) : null}
              </Link>
            ))}
          </div>

          {/* Desktop compact table */}
          <Card className="table-wrap hidden md:block">
            <table>
              <thead>
                <tr>
                  <th>Kickoff</th>
                  <th>Competition</th>
                  <th>Home</th>
                  <th>Away</th>
                  <th>Score</th>
                  <th>Status</th>
                  <th>Analysis</th>
                  <th>
                    <span className="sr-only">Open</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((f) => (
                  <tr key={f.id}>
                    <td className="mono whitespace-nowrap text-[var(--text-muted)]">
                      {formatTime(f.kickoff_time)}
                    </td>
                    <td>
                      <div className="text-[var(--text)]">{f.competition_name}</div>
                      <div className="text-xs text-[var(--text-soft)]">
                        {f.country} · {f.season}
                      </div>
                    </td>
                    <td className="font-medium text-[var(--text)]">{f.home_team_name}</td>
                    <td className="font-medium text-[var(--text)]">{f.away_team_name}</td>
                    <td className="mono text-[var(--text-muted)]">
                      {f.home_score !== null && f.away_score !== null
                        ? `${f.home_score}–${f.away_score}`
                        : "—"}
                    </td>
                    <td>
                      <Badge tone={statusBadgeTone(f.status)}>{f.status}</Badge>
                    </td>
                    <td>
                      <Badge tone={analysisTone(f.analysis_status)}>{f.analysis_status}</Badge>
                      {f.skip_reason ? (
                        <div className="mt-1 max-w-xs truncate text-[11px] text-[var(--warn)]">
                          {f.skip_reason}
                        </div>
                      ) : null}
                    </td>
                    <td className="text-right">
                      <Link
                        href={`/fixtures/${f.id}`}
                        className="text-sm font-medium text-[var(--accent)] hover:underline"
                      >
                        View →
                      </Link>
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
