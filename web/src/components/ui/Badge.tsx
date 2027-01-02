import type { ReactNode } from "react";

type BadgeVariant =
  | "open"
  | "in_progress"
  | "resolved"
  | "closed"
  | "low"
  | "medium"
  | "high"
  | "owner"
  | "agent"
  | "member";

const STATUS_STYLES: Record<"open" | "in_progress" | "resolved" | "closed", string> = {
  open: "border-b-2 border-signal-blue text-signal-blue",
  in_progress: "border-b-2 border-amber text-ink",
  resolved: "border-b-2 border-resolved text-resolved",
  closed: "border-b border-line text-ink-muted",
};

const PRIORITY_MARKERS: Record<"low" | "medium" | "high", string> = {
  low: "bg-line",
  medium: "bg-amber",
  high: "bg-critical",
};

const ROLE_TABS: Record<"owner" | "agent" | "member", string> = {
  owner: "border-l-[3px] border-l-ink",
  agent: "border-l-[3px] border-l-signal-blue",
  member: "border-l-[3px] border-l-line",
};

function isStatus(v: BadgeVariant): v is "open" | "in_progress" | "resolved" | "closed" {
  return v === "open" || v === "in_progress" || v === "resolved" || v === "closed";
}

function isPriority(v: BadgeVariant): v is "low" | "medium" | "high" {
  return v === "low" || v === "medium" || v === "high";
}

interface BadgeProps {
  variant: BadgeVariant;
  children?: ReactNode;
  className?: string;
}

export function Badge({ variant, children, className = "" }: BadgeProps) {
  const content = children ?? variant;

  if (isStatus(variant)) {
    return (
      <span
        className={`inline-flex items-center pb-0.5 text-xs font-medium ${STATUS_STYLES[variant]} ${className}`}
      >
        {content}
      </span>
    );
  }

  if (isPriority(variant)) {
    return (
      <span
        className={`inline-flex items-center gap-1.5 rounded-[3px] border border-line bg-surface px-2 py-0.5 text-xs font-medium text-ink ${className}`}
      >
        <span
          aria-hidden="true"
          className={`inline-block h-2 w-2 shrink-0 rounded-[1px] ${PRIORITY_MARKERS[variant]}`}
        />
        {content}
      </span>
    );
  }

  return (
    <span
      className={`inline-flex items-center rounded-[3px] border border-line bg-paper px-2 py-0.5 text-xs font-medium text-ink ${ROLE_TABS[variant]} ${className}`}
    >
      {content}
    </span>
  );
}
