"use client";

import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";
import type { HealthResponse } from "@/lib/types";
import { Badge } from "./ui";

export default function Header({
  email,
  onLogout,
}: {
  email?: string | null;
  onLogout?: () => void;
}) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then((h) => {
        if (!cancelled) setHealth(h);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-[var(--border)] bg-[var(--bg-panel)] px-4 sm:h-16 sm:px-6">
      <div className="flex items-center gap-2.5">
        <div className="flex h-7 w-7 items-center justify-center rounded-md bg-[var(--accent)] text-xs font-black text-[#062012] lg:hidden">
          B
        </div>
        <div>
          <p className="text-sm font-semibold text-[var(--text)] lg:font-medium">BoomPick</p>
          <p className="hidden text-xs text-[var(--text-soft)] sm:block">
            Automated research · pre-kickoff prediction ledger
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2.5 sm:gap-3">
        <div className="hidden text-right md:block">
          <p className="text-xs font-medium text-[var(--text-muted)]">
            {health ? `Model ${health.model_version}` : failed ? "Backend offline" : "Connecting…"}
          </p>
          <p className="text-[11px] text-[var(--text-soft)]">
            {health ? `${health.provider} · ${health.repository}` : "Health check via /api/health"}
          </p>
        </div>
        <Badge tone={health ? (health.status === "ok" ? "green" : "amber") : failed ? "red" : "gray"}>
          {health ? health.status : failed ? "offline" : "connecting"}
        </Badge>
        {email && onLogout ? (
          <button
            type="button"
            onClick={onLogout}
            className="inline-flex min-h-[36px] items-center rounded-md border border-[var(--border)] px-2.5 py-1 text-xs font-medium text-[var(--text-muted)] hover:bg-[rgba(255,255,255,0.04)] hover:text-[var(--text)]"
          >
            Sign out
          </button>
        ) : null}
      </div>
    </header>
  );
}
