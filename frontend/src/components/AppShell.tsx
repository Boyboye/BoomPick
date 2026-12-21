"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getSession, logout as apiLogout, getSupabaseAccessToken, setSupabaseAccessToken } from "@/lib/api";
import { signOutSupabase } from "@/lib/supabase";
import type { SessionStatus } from "@/lib/types";
import Header from "./Header";
import MobileNav from "./MobileNav";
import Sidebar from "./Sidebar";
import { LoadingState } from "./ui";

export default function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isLoginRoute = pathname === "/login";
  const [session, setSession] = useState<SessionStatus | null>(null);
  const [checking, setChecking] = useState(true);

  const checkSession = useCallback(async () => {
    try {
      const s = await getSession();
      setSession(s);
      if (!s.authenticated && !isLoginRoute) {
        router.replace("/login");
      } else if (s.authenticated && isLoginRoute) {
        router.replace("/");
      }
    } catch {
      setSession({ authenticated: false, email: null, role: null });
      if (!isLoginRoute) router.replace("/login");
    } finally {
      setChecking(false);
    }
  }, [isLoginRoute, router]);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      if (active) void checkSession();
    }, 0);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [checkSession]);

  const handleLogout = useCallback(async () => {
    const token = getSupabaseAccessToken();
    if (token) await signOutSupabase(token);
    setSupabaseAccessToken(null);
    try {
      await apiLogout();
    } finally {
      setSession({ authenticated: false, email: null, role: null });
      router.replace("/login");
    }
  }, [router]);

  if (isLoginRoute) {
    return (
      <div className="min-h-screen bg-[var(--bg)] text-[var(--text)]">
        <main className="mx-auto flex min-h-screen max-w-md items-center px-4 py-8">
          <div className="w-full">{children}</div>
        </main>
      </div>
    );
  }

  if (checking || !session?.authenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--bg)] text-[var(--text)]">
        <LoadingState label="Checking private session..." />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 border-r border-[var(--border)] bg-[var(--bg-panel)] lg:block">
        <Sidebar />
      </aside>

      <div className="lg:pl-60">
        <Header email={session.email} onLogout={() => void handleLogout()} />
        <main className="mx-auto max-w-[1600px] px-4 pb-24 pt-5 sm:px-6 sm:py-8 lg:pb-10">
          {children}
        </main>
      </div>

      <MobileNav />
    </div>
  );
}
