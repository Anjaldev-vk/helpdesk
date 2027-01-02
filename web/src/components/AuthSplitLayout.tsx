import type { ReactNode } from "react";

function DeskIllustration({ compact = false }: { compact?: boolean }) {
  return (
    <svg
      viewBox={compact ? "16 50 488 236" : "0 0 520 320"}
      fill="none"
      aria-hidden="true"
      className={compact ? "h-32 w-full" : "w-full max-w-lg"}
    >
      {/* Desk baseline */}
      <path
        d="M 24 274 Q 260 272 496 274"
        stroke="#14202E"
        strokeWidth="1.5"
        strokeLinecap="round"
      />

      {/* Back knowledge-base document sheet */}
      <path
        d="M 284 64 L 418 64 L 444 90 L 444 252 L 284 252 Z"
        fill="#FFFFFF"
        stroke="#14202E"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      {/* Folded page corner */}
      <path
        d="M 418 64 L 418 90 L 444 90"
        stroke="#14202E"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      {/* Document text lines */}
      <path
        d="M 308 106 L 388 106 M 308 128 L 418 128 M 308 148 L 406 148 M 308 168 L 372 168"
        stroke="#C9D0D8"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
      {/* Highlighted answer excerpt in signal-blue */}
      <path
        d="M 308 194 L 416 194 M 308 212 L 392 212"
        stroke="#1F5FBF"
        strokeWidth="2"
        strokeLinecap="round"
      />

      {/* Foreground ticket card */}
      <rect
        x="72"
        y="96"
        width="246"
        height="156"
        rx="3"
        fill="#EDF0F3"
        stroke="#14202E"
        strokeWidth="1.6"
      />
      {/* Ticket card inner surface */}
      <rect
        x="64"
        y="88"
        width="246"
        height="156"
        rx="3"
        fill="#FFFFFF"
        stroke="#14202E"
        strokeWidth="1.6"
      />
      {/* Ticket top bar divider */}
      <path
        d="M 64 122 L 310 122"
        stroke="#C9D0D8"
        strokeWidth="1.25"
      />
      {/* Small signal-blue priority/status tab */}
      <rect x="82" y="100" width="12" height="12" rx="1" fill="#1F5FBF" />
      <path
        d="M 104 106 L 194 106"
        stroke="#14202E"
        strokeWidth="1.8"
        strokeLinecap="round"
      />

      {/* Ticket body lines */}
      <path
        d="M 82 146 L 274 146 M 82 166 L 252 166 M 82 186 L 214 186"
        stroke="#C9D0D8"
        strokeWidth="1.6"
        strokeLinecap="round"
      />

      {/* Reply / routing indicator at bottom of ticket */}
      <path
        d="M 82 218 L 154 218"
        stroke="#14202E"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <path
        d="M 232 218 L 284 218 M 277 212 L 284 218 L 277 224"
        stroke="#1F5FBF"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Subtle drafting ticks in top-left */}
      <path
        d="M 74 62 L 106 62 M 74 72 L 94 72"
        stroke="#C9D0D8"
        strokeWidth="1.4"
        strokeLinecap="round"
      />
    </svg>
  );
}

interface AuthSplitLayoutProps {
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
}

export default function AuthSplitLayout({
  title,
  subtitle,
  children,
  footer,
}: AuthSplitLayoutProps) {
  return (
    <div className="min-h-screen bg-paper text-ink md:grid md:grid-cols-2">
      <section className="hidden border-r border-line bg-surface p-10 md:flex md:flex-col md:justify-between">
        <div className="inline-flex items-center gap-2 font-display text-lg font-bold tracking-tight text-ink">
          <span
            aria-hidden="true"
            className="inline-block h-3 w-3 shrink-0 rounded-[2px] bg-signal-blue"
          />
          DeskPilot
        </div>

        <div className="my-auto flex flex-col items-start gap-7 py-8">
          <DeskIllustration />
          <div className="space-y-3">
            <div aria-hidden="true" className="h-[3px] w-10 bg-signal-blue" />
            <h2 className="max-w-[16ch] text-[28px] font-bold leading-[1.12] tracking-tight text-ink lg:text-[40px] lg:leading-[1.08]">
              Team helpdesk and <span className="text-signal-blue">document search</span>
            </h2>
            <p className="text-base text-ink-muted">
              Track support requests, assign teams, and find answers in your company docs.
            </p>
          </div>
        </div>

        <p className="text-xs text-ink-muted">DeskPilot helpdesk</p>
      </section>

      <main className="flex min-h-screen flex-col justify-center px-4 py-8 sm:px-8">
        <div className="mx-auto w-full max-w-md space-y-6">
          <div className="overflow-hidden rounded-[3px] border border-line bg-surface px-3 pb-2 pt-2.5 md:hidden">
            <div className="inline-flex items-center gap-2 font-display text-base font-bold tracking-tight text-ink">
              <span
                aria-hidden="true"
                className="inline-block h-2.5 w-2.5 shrink-0 rounded-[2px] bg-signal-blue"
              />
              DeskPilot
            </div>
            <DeskIllustration compact />
          </div>

          <div className="space-y-1.5">
            <h1 className="text-[28px] font-bold leading-[1.2] tracking-tight text-ink">
              {title}
            </h1>
            {subtitle && <p className="text-sm text-ink-muted">{subtitle}</p>}
          </div>

          {children}

          {footer}
        </div>
      </main>
    </div>
  );
}
