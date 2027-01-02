import { useState, type ReactNode } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";

import { aiApi } from "../aiApi";
import { api, useMeQuery } from "../api";
import { loggedOut } from "../features/auth/authSlice";
import { useAppDispatch } from "../hooks";
import { useTicketFilters } from "../stores/ticketFilters";
import { Button } from "./ui";

const NAV_ITEMS = [
  { to: "/tickets", label: "Tickets" },
  { to: "/team", label: "Team" },
  { to: "/documents", label: "Documents" },
  { to: "/ask", label: "Ask" },
];

function Wordmark() {
  return (
    <Link
      to="/tickets"
      className="inline-flex items-center gap-2 font-display text-lg font-bold tracking-tight text-ink"
    >
      <span
        aria-hidden="true"
        className="inline-block h-3 w-3 shrink-0 rounded-[2px] bg-signal-blue"
      />
      DeskPilot
    </Link>
  );
}

export default function AppLayout({ children }: { children: ReactNode }) {
  const { data: me } = useMeQuery();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const resetFilters = useTicketFilters((s) => s.reset);
  const [menuOpen, setMenuOpen] = useState(false);

  function logout() {
    dispatch(loggedOut());
    dispatch(api.util.resetApiState());
    dispatch(aiApi.util.resetApiState());
    resetFilters();
    navigate("/login");
  }

  const railLinkClass = ({ isActive }: { isActive: boolean }) =>
    `block rounded-[3px] border-l-2 px-3 py-2 text-sm font-medium transition-colors ${
      isActive
        ? "border-signal-blue bg-paper text-ink"
        : "border-transparent text-ink-muted hover:bg-paper hover:text-ink"
    }`;

  return (
    <div className="min-h-screen bg-paper text-ink sm:flex">
      <aside className="hidden sm:sticky sm:top-0 sm:flex sm:h-screen sm:w-52 sm:shrink-0 sm:flex-col sm:justify-between sm:border-r sm:border-line sm:bg-surface sm:px-4 sm:py-5">
        <div className="space-y-6">
          <div className="px-1">
            <Wordmark />
          </div>
          <nav aria-label="Primary" className="space-y-1">
            {NAV_ITEMS.map((item) => (
              <NavLink key={item.to} to={item.to} className={railLinkClass}>
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="space-y-3 border-t border-line pt-4">
          {me?.email && (
            <p className="truncate px-1 text-xs font-medium text-ink-muted">{me.email}</p>
          )}
          <Button type="button" variant="secondary" className="w-full" onClick={logout}>
            Log out
          </Button>
        </div>
      </aside>

      <header className="border-b border-line bg-surface sm:hidden">
        <div className="flex h-14 items-center justify-between px-4">
          <Wordmark />
          <button
            type="button"
            aria-label="Toggle navigation"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((o) => !o)}
            className="inline-flex items-center justify-center rounded-[3px] border border-line p-2 text-ink hover:bg-paper"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              {menuOpen ? (
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              ) : (
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
              )}
            </svg>
          </button>
        </div>

        {menuOpen && (
          <div className="border-t border-line bg-surface px-4 py-3">
            <nav aria-label="Mobile" className="flex flex-col gap-1">
              {NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={railLinkClass}
                  onClick={() => setMenuOpen(false)}
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
            <div className="mt-3 border-t border-line pt-3">
              {me?.email && (
                <p className="mb-2 truncate text-xs font-medium text-ink-muted">{me.email}</p>
              )}
              <Button type="button" variant="secondary" className="w-full" onClick={logout}>
                Log out
              </Button>
            </div>
          </div>
        )}
      </header>

      <div className="min-w-0 flex-1 px-4 py-6 sm:px-8 sm:py-8">
        <div className="mx-auto max-w-5xl">{children}</div>
      </div>
    </div>
  );
}
