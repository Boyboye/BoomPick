import type { Market, SelectionName } from "./types";

export function todayISO(): string {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function formatOdds(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  return value.toFixed(2);
}

export function formatPercent(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  const pct = value <= 1 ? value * 100 : value;
  return `${pct.toFixed(digits)}%`;
}

export function formatMoney(value: number | null | undefined, currency = "₦"): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  const sign = value > 0 ? "+" : value < 0 ? "-" : "";
  return `${sign}${currency}${Math.abs(value).toLocaleString(undefined, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  })}`;
}

export function formatKobo(kobo: number | null | undefined, signed = false): string {
  if (kobo === null || kobo === undefined || !Number.isFinite(kobo)) return "—";
  const naira = kobo / 100;
  const sign = signed ? (naira > 0 ? "+" : naira < 0 ? "-" : "") : naira < 0 ? "-" : "";
  return `${sign}₦${Math.abs(naira).toLocaleString(undefined, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  })}`;
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = iso.length === 10 ? new Date(`${iso}T00:00:00`) : new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function formatTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

export function marketLabel(market: Market): string {
  const map: Record<Market, string> = {
    "1x2": "1X2",
    double_chance: "Double chance",
    over_1_5: "Over 1.5 goals",
    over_2_5: "Over 2.5 goals",
    over_3_5: "Over 3.5 goals",
    under_2_5: "Under 2.5 goals",
    under_3_5: "Under 3.5 goals",
    draw_no_bet: "Draw no bet",
    btts: "Both teams to score",
  };
  return map[market] ?? market;
}

export function selectionLabel(selection: SelectionName): string {
  const map: Record<SelectionName, string> = {
    home: "Home",
    draw: "Draw",
    away: "Away",
    home_or_draw: "Home or Draw (1X)",
    draw_or_away: "Draw or Away (X2)",
    home_or_away: "Home or Away (12)",
    over: "Over",
    under: "Under",
    yes: "Yes",
    no: "No",
  };
  return map[selection] ?? selection;
}

export function marketSelectionLabel(market: Market, selection: SelectionName): string {
  if (market === "1x2") return selectionLabel(selection);
  if (market === "double_chance") return selectionLabel(selection);
  if (market === "draw_no_bet") return `DNB: ${selectionLabel(selection)}`;
  if (market === "btts") return `BTTS: ${selectionLabel(selection)}`;
  if (market.startsWith("over_") || market.startsWith("under_")) {
    const line = market.replace("over_", "").replace("under_", "").replace("_", ".");
    const dir = market.startsWith("over_") ? "Over" : "Under";
    return `${dir} ${line}`;
  }
  return `${marketLabel(market)} — ${selectionLabel(selection)}`;
}

export type BadgeTone = "green" | "red" | "amber" | "blue" | "gray";

export function statusBadgeTone(status: string): BadgeTone {
  const s = status.toLowerCase();
  if (["won", "qualified", "analysed", "finished", "recommended", "complete", "success"].includes(s)) {
    return "green";
  }
  if (["lost", "rejected", "failed", "cancelled", "abandoned"].includes(s)) return "red";
  if (["pending", "scheduled", "live", "postponed", "void", "skipped", "partial", "running"].includes(s)) {
    return "amber";
  }
  if (["info"].includes(s)) return "blue";
  return "gray";
}

export function formatSignedPercent(value: number): string {
  const pct = value * 100;
  const sign = pct > 0 ? "+" : "";
  return `${sign}${pct.toFixed(1)}%`;
}
