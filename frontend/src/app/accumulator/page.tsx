"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { generateAccumulator, getAccumulator, todayISO } from "@/lib/api";
import {
  formatDate,
  formatMoney,
  formatOdds,
  formatPercent,
  marketSelectionLabel,
} from "@/lib/format";
import type { AccumulatorPlan } from "@/lib/types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  FieldLabel,
  LoadingState,
  PageHeader,
  ProbabilityBar,
  Section,
  StatCard,
  TextInput,
} from "@/components/ui";

type LoadState = "loading" | "ready" | "error";

export default function AccumulatorPage() {
  const [date, setDate] = useState(todayISO());
  const [target, setTarget] = useState("5.0");
  const [stake, setStake] = useState("10");
  const [plan, setPlan] = useState<AccumulatorPlan | null>(null);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState("");
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    if (!date) return;
    await Promise.resolve();
    setState("loading");
    setError("");
    try {
      setPlan(await getAccumulator({ date, target: Number(target) || 5 }));
      setState("ready");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load accumulator");
      setState("error");
    }
  }, [date, target]);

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

  const onGenerate = async () => {
    setGenerating(true);
    setGenerateError("");
    setNotice("");
    try {
      const saved = await generateAccumulator({
        date,
        target: Number(target) || 5,
        stake: Number(stake) || 10,
      });
      setPlan(saved);
      setNotice(
        saved.saved
          ? `Saved accumulator ${saved.accumulator_id ?? ""} for ${saved.date}.`
          : "Generation completed but the plan was not saved.",
      );
    } catch (e) {
      setGenerateError(e instanceof Error ? e.message : "Unable to generate accumulator");
    } finally {
      setGenerating(false);
    }
  };

  const showNoBet = state === "ready" && (!plan || !plan.recommended);

  return (
    <>
      <PageHeader
        title="Accumulator"
        description="The daily plan targeting your chosen odds, with explicit probability and risk disclosures."
        action={
          <Link href="/shortlist" className="text-sm font-medium text-[var(--accent)] hover:underline">
            Review shortlist →
          </Link>
        }
      />

      <Card className="mb-6">
        <div className="grid gap-4 px-5 py-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <FieldLabel htmlFor="acc-date">Date</FieldLabel>
            <TextInput id="acc-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </div>
          <div>
            <FieldLabel htmlFor="acc-target">Target odds</FieldLabel>
            <TextInput
              id="acc-target"
              type="number"
              min="1.01"
              step="0.1"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
            />
          </div>
          <div>
            <FieldLabel htmlFor="acc-stake">Stake</FieldLabel>
            <TextInput
              id="acc-stake"
              type="number"
              min="1"
              step="1"
              value={stake}
              onChange={(e) => setStake(e.target.value)}
            />
          </div>
          <div className="flex items-end gap-2">
            <Button variant="secondary" onClick={() => void load()} disabled={state === "loading"}>
              Reload
            </Button>
            <Button onClick={() => void onGenerate()} disabled={generating || !date}>
              {generating ? "Generating…" : "Generate / save today's accumulator"}
            </Button>
          </div>
        </div>
      </Card>

      {generateError ? <div className="mb-5"><ErrorState title="Generation failed" message={generateError} /></div> : null}
      {notice ? (
        <div className="mb-5 rounded-lg border border-[var(--border-strong)] bg-[var(--bg-panel-alt)] px-4 py-3 text-sm text-[var(--text-muted)]">
          {notice}
        </div>
      ) : null}

      {state === "loading" ? (
        <Card className="p-6"><LoadingState label="Loading accumulator plan..." /></Card>
      ) : state === "error" ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : showNoBet ? (
        <Card className="p-6">
          <EmptyState
            title="No recommended accumulator today"
            description={
              plan?.reason ??
              "No qualifying combination met the target odds and edge requirements. This is a deliberate outcome, not a failure."
            }
          />
          <div className="mx-auto mt-6 max-w-2xl rounded-lg border border-[var(--border)] bg-[var(--bg-panel-alt)] px-5 py-4 text-sm leading-relaxed text-[var(--text-muted)]">
            <p className="font-semibold text-[var(--text)]">No-bet principle</p>
            <p className="mt-2">
              BoomPick only recommends an accumulator when the combined odds and estimated probabilities
              justify the risk. When the edge is too thin, the correct decision is to skip the bet. Do not
              force a plan to reach 5.00.
            </p>
          </div>
        </Card>
      ) : plan ? (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
            <StatCard label="Date" value={formatDate(plan.date)} sub={`target ${formatOdds(plan.target_odds)}`} />
            <StatCard label="Combined odds" value={formatOdds(plan.combined_odds)} tone="green" />
            <StatCard label="Est. probability" value={formatPercent(plan.estimated_probability)} tone="blue" />
            <StatCard label="Legs" value={String(plan.selection_count)} />
            <StatCard
              label="Expected return"
              value={formatMoney(plan.expected_return)}
              sub={`per ${formatMoney(Number(stake) || 10, "")} stake`}
              tone={plan.expected_return >= 0 ? "green" : "red"}
            />
            <StatCard
              label="Saved"
              value={plan.saved ? "Yes" : "No"}
              sub={plan.accumulator_id ? `ID ${plan.accumulator_id}` : "not persisted yet"}
              tone={plan.saved ? "green" : "amber"}
            />
          </div>

          <Section
            title="Recommended legs"
            description={`${plan.selection_count} selections · model ${plan.model_version}`}
            action={<Badge tone="green">Recommended</Badge>}
          >
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Fixture</th>
                    <th>Market / selection</th>
                    <th>Odds</th>
                    <th>Est. prob</th>
                    <th>Reason</th>
                    <th>Analysis</th>
                  </tr>
                </thead>
                <tbody>
                  {plan.selections.map((s, i) => (
                    <tr key={`${s.fixture_id}-${s.market}-${i}`}>
                      <td className="mono text-[var(--text-soft)]">{i + 1}</td>
                      <td className="font-medium text-[var(--text)]">{s.fixture_label}</td>
                      <td>{marketSelectionLabel(s.market, s.selection)}</td>
                      <td className="mono">{formatOdds(s.odds)}</td>
                      <td className="mono text-[var(--accent)]">{formatPercent(s.estimated_probability)}</td>
                      <td className="text-[var(--text-muted)]">{s.reason}</td>
                      <td>
                        <Link
                          href={`/fixtures/${s.fixture_id}`}
                          className="text-sm text-[var(--accent)] hover:underline"
                        >
                          View →
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Section>

          <div className="grid gap-6 xl:grid-cols-2">
            <Section title="Combined probability" description="Product of individual estimated probabilities.">
              <ProbabilityBar value={plan.estimated_probability} label="Estimated to win all legs" />
              <p className="mt-4 text-sm text-[var(--text-muted)]">
                At combined odds of <span className="mono font-semibold text-[var(--text)]">{formatOdds(plan.combined_odds)}</span>,
                the estimated return per unit staked is{" "}
                <span className="mono font-semibold text-[var(--text)]">
                  {formatMoney(plan.expected_return, "")}
                </span>
                .
              </p>
            </Section>

            <Section title="Risk flags" description="Conditions that reduce confidence in this plan.">
              {plan.risk_flags.length === 0 ? (
                <p className="text-sm text-[var(--text-soft)]">No explicit risk flags were recorded.</p>
              ) : (
                <ul className="list-inside list-disc space-y-2 text-sm text-[var(--warn)]">
                  {plan.risk_flags.map((flag, i) => (
                    <li key={`${flag}-${i}`}>{flag}</li>
                  ))}
                </ul>
              )}
            </Section>
          </div>

          <div className="rounded-xl border border-[var(--border-strong)] bg-[var(--bg-panel-alt)] px-5 py-4">
            <h3 className="text-sm font-semibold text-[var(--text)]">Independence disclosure</h3>
            <p className="mt-2 text-sm leading-relaxed text-[var(--text-muted)]">
              {plan.independence_disclosure}
            </p>
            <p className="mt-3 text-xs leading-relaxed text-[var(--text-soft)]">
              This is a model output for research and entertainment, not financial advice. Stake only what you
              can afford to lose, and never chase losses. No bet is a valid outcome.
            </p>
          </div>
        </div>
      ) : null}
    </>
  );
}
