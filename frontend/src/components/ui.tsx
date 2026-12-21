import type {
  ButtonHTMLAttributes,
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
} from "react";
import type { BadgeTone } from "@/lib/format";

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`rounded-xl border border-[var(--border)] bg-[var(--bg-panel)] ${className}`}
    >
      {children}
    </div>
  );
}

export function Section({
  title,
  description,
  action,
  children,
  className = "",
}: {
  title: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Card className={className}>
      <div className="flex flex-col gap-3 border-b border-[var(--border)] px-5 py-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-[var(--text)]">{title}</h2>
          {description ? (
            <p className="mt-1 text-sm text-[var(--text-muted)]">{description}</p>
          ) : null}
        </div>
        {action ? <div className="shrink-0">{action}</div> : null}
      </div>
      <div className="px-5 py-4">{children}</div>
    </Card>
  );
}

export function StatCard({
  label,
  value,
  sub,
  tone = "default",
}: {
  label: string;
  value: string;
  sub?: string;
  tone?: "default" | "green" | "red" | "amber" | "blue";
}) {
  const toneClass: Record<string, string> = {
    default: "text-[var(--text)]",
    green: "text-[var(--accent)]",
    red: "text-[var(--danger)]",
    amber: "text-[var(--warn)]",
    blue: "text-[var(--info)]",
  };
  return (
    <Card className="px-4 py-4">
      <p className="text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">
        {label}
      </p>
      <p className={`mt-2 text-2xl font-semibold mono ${toneClass[tone]}`}>{value}</p>
      {sub ? <p className="mt-1.5 text-xs text-[var(--text-soft)]">{sub}</p> : null}
    </Card>
  );
}

export function Badge({
  children,
  tone = "gray",
  className = "",
}: {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  const tones: Record<BadgeTone, string> = {
    green: "bg-[var(--accent-soft)] text-[var(--accent)] border border-[rgba(61,214,140,0.25)]",
    red: "bg-[var(--danger-soft)] text-[var(--danger)] border border-[rgba(248,113,113,0.25)]",
    amber: "bg-[var(--warn-soft)] text-[var(--warn)] border border-[rgba(251,191,36,0.25)]",
    blue: "bg-[var(--info-soft)] text-[var(--info)] border border-[rgba(96,165,250,0.25)]",
    gray: "bg-[#1a2635] text-[var(--text-muted)] border border-[var(--border)]",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium capitalize whitespace-nowrap ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-[var(--border-strong)] bg-[rgba(255,255,255,0.01)] px-6 py-12 text-center">
      <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-[var(--bg-elevated)] text-[var(--text-muted)]">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M9 3h6l4 4v12a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"
            stroke="currentColor"
            strokeWidth="1.5"
          />
          <path d="M9 13h6M9 17h3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      </div>
      <h3 className="text-sm font-semibold text-[var(--text)]">{title}</h3>
      {description ? (
        <p className="mt-1 max-w-md text-sm text-[var(--text-muted)]">{description}</p>
      ) : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 px-6 py-14 text-sm text-[var(--text-muted)]">
      <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-[var(--border-strong)] border-t-[var(--accent)]" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="rounded-lg border border-[rgba(248,113,113,0.3)] bg-[var(--danger-soft)] px-5 py-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h3 className="text-sm font-semibold text-[var(--danger)]">{title}</h3>
          <p className="mt-1 text-sm text-[#fca5a5]">{message}</p>
        </div>
        {onRetry ? (
          <button
            onClick={onRetry}
            className="inline-flex shrink-0 items-center rounded-md border border-[rgba(248,113,113,0.35)] px-3 py-1.5 text-xs font-medium text-[var(--danger)] hover:bg-[rgba(248,113,113,0.1)]"
          >
            Try again
          </button>
        ) : null}
      </div>
    </div>
  );
}

export function ProbabilityBar({
  value,
  label,
  tone = "accent",
}: {
  value: number; // 0-1
  label?: string;
  tone?: "accent" | "blue" | "amber";
}) {
  const pct = Math.max(0, Math.min(1, value)) * 100;
  const color =
    tone === "blue"
      ? "bg-[var(--info)]"
      : tone === "amber"
        ? "bg-[var(--warn)]"
        : "bg-[var(--accent)]";
  return (
    <div>
      <div className="flex items-center justify-between gap-3 text-xs">
        <span className="text-[var(--text-muted)]">{label ?? "Probability"}</span>
        <span className="mono text-[var(--text)]">{pct.toFixed(1)}%</span>
      </div>
      <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[#1e2d3d]">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

export function KeyValue({
  label,
  value,
}: {
  label: string;
  value: ReactNode;
}) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-dashed border-[rgba(36,52,71,0.7)] py-2 last:border-0">
      <dt className="text-sm text-[var(--text-muted)]">{label}</dt>
      <dd className="text-sm font-medium text-[var(--text)] text-right">{value}</dd>
    </div>
  );
}

export function PageHeader({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-[var(--text)]">{title}</h1>
        {description ? (
          <p className="mt-1.5 max-w-2xl text-sm text-[var(--text-muted)]">{description}</p>
        ) : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}

export function FieldLabel({
  children,
  htmlFor,
}: {
  children: ReactNode;
  htmlFor?: string;
}) {
  return (
    <label
      htmlFor={htmlFor}
      className="mb-1.5 block text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]"
    >
      {children}
    </label>
  );
}

export function SelectInput(props: SelectHTMLAttributes<HTMLSelectElement>) {
  const { className = "", children, ...rest } = props;
  return (
    <select
      className={`min-h-[44px] w-full rounded-md border border-[var(--border)] bg-[var(--bg-panel-alt)] px-3 py-2 text-sm text-[var(--text)] outline-none focus:border-[var(--border-strong)] focus:ring-1 focus:ring-[var(--border-strong)] ${className}`}
      {...rest}
    >
      {children}
    </select>
  );
}

export function TextInput(props: InputHTMLAttributes<HTMLInputElement>) {
  const { className = "", ...rest } = props;
  return (
    <input
      className={`min-h-[44px] w-full rounded-md border border-[var(--border)] bg-[var(--bg-panel-alt)] px-3 py-2 text-sm text-[var(--text)] outline-none placeholder:text-[var(--text-soft)] focus:border-[var(--border-strong)] focus:ring-1 focus:ring-[var(--border-strong)] ${className}`}
      {...rest}
    />
  );
}

export function Button({
  children,
  variant = "primary",
  className = "",
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
}) {
  const variants: Record<string, string> = {
    primary:
      "bg-[var(--accent)] text-[#062012] hover:bg-[#4ee39a] border border-transparent font-semibold",
    secondary:
      "bg-[var(--bg-elevated)] text-[var(--text)] hover:bg-[#223247] border border-[var(--border)]",
    ghost:
      "bg-transparent text-[var(--text-muted)] hover:text-[var(--text)] hover:bg-[rgba(255,255,255,0.04)] border border-transparent",
    danger:
      "bg-[var(--danger-soft)] text-[var(--danger)] hover:bg-[rgba(248,113,113,0.18)] border border-[rgba(248,113,113,0.25)]",
  };
  return (
    <button
      className={`inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md px-4 py-2 text-sm transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${variants[variant]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
}
