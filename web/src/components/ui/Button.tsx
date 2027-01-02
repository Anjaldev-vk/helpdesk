import type { ButtonHTMLAttributes, ReactNode } from "react";

import { Spinner } from "./Spinner";

type Variant = "primary" | "secondary" | "danger";

const VARIANTS: Record<Variant, string> = {
  primary:
    "bg-signal-blue text-surface border border-ink shadow-[3px_3px_0_0_var(--color-ink)] hover:brightness-95 active:translate-x-[3px] active:translate-y-[3px] active:shadow-none focus-visible:ring-signal-blue",
  secondary:
    "bg-surface text-ink border border-ink hover:bg-paper active:translate-x-[1px] active:translate-y-[1px] focus-visible:ring-signal-blue",
  danger:
    "bg-critical text-surface border border-ink hover:brightness-95 active:translate-x-[1px] active:translate-y-[1px] focus-visible:ring-critical",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  loading?: boolean;
  children: ReactNode;
}

export function Button({
  variant = "primary",
  loading = false,
  disabled,
  className = "",
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-[3px] px-4 py-2 text-sm font-medium transition-[transform,box-shadow,background-color] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 disabled:translate-x-0 disabled:translate-y-0 ${VARIANTS[variant]} ${className}`}
      {...props}
    >
      {loading && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  );
}
