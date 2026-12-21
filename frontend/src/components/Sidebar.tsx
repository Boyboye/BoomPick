"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export const NAV_ITEMS = [
  {
    href: "/",
    label: "Today",
    mobileLabel: "Today",
    icon: "M4 13h6V4H4v9Zm0 7h6v-5H4v5Zm10 0h6v-9h-6v9Zm0-16v5h6V4h-6Z",
  },
  {
    href: "/fixtures",
    label: "Fixtures",
    mobileLabel: "Fixtures",
    icon: "M8 3v2M16 3v2M4 8h16M5 5h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z",
  },
  {
    href: "/history",
    label: "History",
    mobileLabel: "History",
    icon: "M12 8v4l3 2m6-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
  },
  {
    href: "/performance",
    label: "Performance",
    mobileLabel: "Stats",
    icon: "M5 20V10m7 10V4m7 16v-7",
  },
  {
    href: "/automation",
    label: "Automation",
    mobileLabel: "Jobs",
    icon: "M12 6v6l4 2M4 12a8 8 0 1 0 8-8",
  },
];

export default function Sidebar({
  onNavigate,
  className = "",
}: {
  onNavigate?: () => void;
  className?: string;
}) {
  const pathname = usePathname();

  return (
    <nav className={`flex h-full flex-col ${className}`} aria-label="Main navigation">
      <div className="flex h-16 items-center gap-2.5 border-b border-[var(--border)] px-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--accent)] font-black text-[#062012]">
          B
        </div>
        <div>
          <div className="text-sm font-bold tracking-tight text-[var(--text)]">BoomPick</div>
          <div className="text-[10px] uppercase tracking-widest text-[var(--text-soft)]">
            Football intelligence
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-5">
        <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-widest text-[var(--text-soft)]">
          Version 1 Workspace
        </p>
        <ul className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href) ||
                  (item.href === "/performance" && pathname.startsWith("/analytics"));
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  onClick={onNavigate}
                  aria-current={active ? "page" : undefined}
                  className={`flex min-h-[44px] items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors ${
                    active
                      ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "text-[var(--text-muted)] hover:bg-[rgba(255,255,255,0.04)] hover:text-[var(--text)]"
                  }`}
                >
                  <svg
                    width="18"
                    height="18"
                    viewBox="0 0 24 24"
                    fill="none"
                    aria-hidden="true"
                    className="shrink-0"
                  >
                    <path
                      d={item.icon}
                      stroke="currentColor"
                      strokeWidth="1.6"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </div>

      <div className="border-t border-[var(--border)] px-5 py-4">
        <p className="text-[11px] leading-relaxed text-[var(--text-soft)]">
          Probabilities are statistical estimates, never guarantees.{" "}
          <span className="font-semibold text-[var(--accent)]">Pre-kickoff locked.</span>
        </p>
      </div>
    </nav>
  );
}
