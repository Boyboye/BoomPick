"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { getSession, login, setSupabaseAccessToken } from "@/lib/api";
import { AUTH_MODE, signInWithPassword, supabaseConfigured } from "@/lib/supabase";
import { Button, Card, ErrorState, FieldLabel, TextInput } from "@/components/ui";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      if (AUTH_MODE === "supabase") {
        if (!supabaseConfigured()) {
          throw new Error("Supabase is not configured. Add NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.");
        }
        const session = await signInWithPassword(email.trim(), password);
        setSupabaseAccessToken(session.access_token);
        const verified = await getSession();
        if (!verified.authenticated) throw new Error("Supabase session was not accepted by the API.");
      } else {
        await login(email.trim(), password);
      }
      router.replace("/");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid email or password");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="p-6 sm:p-7">
      <div className="mb-6 flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--accent)] text-base font-black text-[#062012]">
          B
        </div>
        <div>
          <h1 className="text-lg font-semibold text-[var(--text)]">BoomPick</h1>
          <p className="text-sm text-[var(--text-muted)]">Private football intelligence workspace</p>
        </div>
      </div>
      <h2 className="mb-4 text-base font-semibold text-[var(--text)]">Sign in</h2>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <FieldLabel htmlFor="email">Email</FieldLabel>
          <TextInput id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" />
        </div>
        <div>
          <FieldLabel htmlFor="password">Password</FieldLabel>
          <TextInput id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" />
        </div>
        {error ? <ErrorState message={error} /> : null}
        <Button type="submit" className="w-full" disabled={loading}>
          {loading ? "Signing in..." : "Sign in"}
        </Button>
      </form>
      <p className="mt-5 text-center text-xs text-[var(--text-soft)]">
        {AUTH_MODE === "supabase"
          ? "Sign in with your Supabase account. Keys stay on the server."
          : "Local founder mode. Set AUTH_MODE=supabase to use Supabase Auth."}
      </p>
    </Card>
  );
}
