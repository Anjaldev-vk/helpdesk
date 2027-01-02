import type { ReactNode } from "react";

interface ErrorMessageProps {
  message?: string;
  children?: ReactNode;
  className?: string;
}

export function ErrorMessage({ message, children, className = "" }: ErrorMessageProps) {
  if (!message && !children) return null;
  return (
    <div
      role="alert"
      className={`rounded-[3px] border border-critical border-l-4 bg-surface px-3.5 py-2.5 text-sm text-critical ${className}`}
    >
      {message ?? children}
    </div>
  );
}
