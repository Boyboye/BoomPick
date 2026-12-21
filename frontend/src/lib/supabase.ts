export const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
export const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";
export const AUTH_MODE = (process.env.NEXT_PUBLIC_AUTH_MODE ?? "local").toLowerCase();

export function supabaseConfigured(): boolean {
  return SUPABASE_URL.length > 0 && SUPABASE_ANON_KEY.length > 0;
}

export interface SupabaseSession {
  access_token: string;
  user: { id: string; email?: string };
}

export async function signInWithPassword(email: string, password: string): Promise<SupabaseSession> {
  if (!supabaseConfigured()) {
    throw new Error(
      "Supabase is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.",
    );
  }
  const res = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, {
    method: "POST",
    headers: { apikey: SUPABASE_ANON_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      body.msg ?? body.message ?? body.error_description ?? "Supabase sign-in failed",
    );
  }
  return body as SupabaseSession;
}

export async function signOutSupabase(accessToken: string): Promise<void> {
  if (!supabaseConfigured()) return;
  await fetch(`${SUPABASE_URL}/auth/v1/logout`, {
    method: "POST",
    headers: { apikey: SUPABASE_ANON_KEY, Authorization: `Bearer ${accessToken}` },
  }).catch(() => undefined);
}
