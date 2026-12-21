import type {
  AccumulatorPlan,
  AnalysisRunResult,
  AnalyticsSummary,
  AutomationRunRecord,
  FixtureView,
  HealthResponse,
  ManualOddsRequest,
  MarketProbabilityView,
  MatchAnalysis,
  Period,
  PredictionRecord,
  ResultStatus,
  SelectionCandidate,
  SessionStatus,
  SettlementSummary,
} from "./types";
import { todayISO } from "./format";

export { todayISO } from "./format";

export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(message: string, status: number, body: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

async function parseBody(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

function errorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === "object") {
    const rec = body as Record<string, unknown>;
    if (typeof rec.detail === "string") return rec.detail;
    if (typeof rec.message === "string") return rec.message;
    if (typeof rec.error === "string") return rec.error;
  }
  if (typeof body === "string" && body.trim()) return body;
  return fallback;
}

const SUPABASE_TOKEN_KEY = "boompick_supabase_access_token";

export function setSupabaseAccessToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem(SUPABASE_TOKEN_KEY, token);
  else window.localStorage.removeItem(SUPABASE_TOKEN_KEY);
}

export function getSupabaseAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(SUPABASE_TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getSupabaseAccessToken();
  const headers = new Headers(init.headers);
  headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`/api${path}`, { ...init, headers, credentials: "include" });
  const body = await parseBody(res);
  if (!res.ok) {
    throw new ApiError(errorMessage(body, `Request failed (${res.status})`), res.status, body);
  }
  return body as T;
}

export async function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/health");
}

export async function getSession(): Promise<SessionStatus> {
  return request<SessionStatus>("/auth/session");
}

export async function login(email: string, password: string): Promise<SessionStatus> {
  return request<SessionStatus>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function logout(): Promise<void> {
  setSupabaseAccessToken(null);
  try {
    await request<void>("/auth/logout", { method: "POST" });
  } catch {
    // ignore logout errors
  }
}

export async function getFixtures(onDate?: string): Promise<FixtureView[]> {
  const date = onDate ?? todayISO();
  return request<FixtureView[]>(`/fixtures?date=${encodeURIComponent(date)}`);
}

export async function getAnalysis(fixtureId: string): Promise<MatchAnalysis> {
  return request<MatchAnalysis>(`/analysis/${encodeURIComponent(fixtureId)}`);
}

export async function runAnalysis(date: string, sandbox = false): Promise<AnalysisRunResult> {
  return request<AnalysisRunResult>(
    `/analysis/run?date=${encodeURIComponent(date)}&sandbox=${sandbox}`,
    { method: "POST" },
  );
}

export interface SelectionQuery {
  date?: string;
  sort?: "ev" | "probability" | "confidence";
}

export async function getSelections(query: SelectionQuery | string = {}): Promise<SelectionCandidate[]> {
  const q = typeof query === "string" ? { date: query } : query;
  const params = new URLSearchParams();
  if (q.date) params.set("date", q.date);
  if (q.sort) params.set("sort", q.sort);
  return request<SelectionCandidate[]>(`/selections?${params.toString()}`);
}

export async function getAccumulator(
  dateOrQuery: string | { date: string; target?: number },
  targetArg?: number,
): Promise<AccumulatorPlan> {
  const date = typeof dateOrQuery === "string" ? dateOrQuery : dateOrQuery.date;
  const target = typeof dateOrQuery === "string" ? targetArg : dateOrQuery.target;
  const params = new URLSearchParams({ date });
  if (target !== undefined) params.set("target", String(target));
  return request<AccumulatorPlan>(`/accumulator?${params.toString()}`);
}

export async function generateAccumulator(
  dateOrQuery: string | { date: string; target: number; stake: number },
  targetArg?: number,
  stakeArg?: number,
): Promise<AccumulatorPlan> {
  const date = typeof dateOrQuery === "string" ? dateOrQuery : dateOrQuery.date;
  const target = typeof dateOrQuery === "string" ? (targetArg ?? 5) : dateOrQuery.target;
  const stake = typeof dateOrQuery === "string" ? (stakeArg ?? 10) : dateOrQuery.stake;
  const params = new URLSearchParams({ date, target: String(target), stake: String(stake) });
  return request<AccumulatorPlan>(`/accumulator/generate?${params.toString()}`, { method: "POST" });
}

export async function addManualOdds(
  fixtureId: string,
  payload: ManualOddsRequest,
): Promise<MarketProbabilityView[]> {
  return request<MarketProbabilityView[]>(`/fixtures/${encodeURIComponent(fixtureId)}/odds`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface PredictionQuery {
  date?: string;
  result?: ResultStatus;
  market?: string;
  modelVersion?: string;
  model_version?: string;
}

export async function getPredictions(query: PredictionQuery = {}): Promise<PredictionRecord[]> {
  const params = new URLSearchParams();
  if (query.date) params.set("date", query.date);
  if (query.result) params.set("result", query.result);
  if (query.market) params.set("market", query.market);
  const modelVersion = query.modelVersion ?? query.model_version;
  if (modelVersion) params.set("model_version", modelVersion);
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return request<PredictionRecord[]>(`/predictions${suffix}`);
}

export async function updatePredictionResult(
  predictionId: string,
  payload: {
    result_status: ResultStatus;
    actual_outcome?: boolean | null;
    settlement_notes?: string;
  },
): Promise<PredictionRecord> {
  return request<PredictionRecord>(`/predictions/${encodeURIComponent(predictionId)}/result`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function clearSandboxPredictions(): Promise<{ removed: number }> {
  return request<{ removed: number }>("/predictions/sandbox", { method: "DELETE" });
}

export async function getAnalytics(period: Period = "month"): Promise<AnalyticsSummary> {
  return request<AnalyticsSummary>(`/analytics?period=${encodeURIComponent(period)}`);
}

export async function getAutomationRuns(limit = 30): Promise<AutomationRunRecord[]> {
  return request<AutomationRunRecord[]>(`/automation/runs?limit=${limit}`);
}

export async function runAutomationPipeline(
  date: string,
  sandbox = false,
): Promise<AnalysisRunResult> {
  return request<AnalysisRunResult>(
    `/automation/run?date=${encodeURIComponent(date)}&sandbox=${sandbox}`,
    { method: "POST" },
  );
}

export async function settlePendingPredictions(): Promise<SettlementSummary> {
  return request<SettlementSummary>("/automation/settle", { method: "POST" });
}
