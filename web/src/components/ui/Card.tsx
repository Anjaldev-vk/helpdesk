import type { HTMLAttributes, ReactNode } from "react";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

export function Card({ className = "", children, ...props }: CardProps) {
  return (
    <div
      className={`rounded-[3px] border border-line bg-surface p-6 ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
