import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import { Provider } from "react-redux";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { aiApi } from "../aiApi";
import { api } from "../api";
import authReducer from "../features/auth/authSlice";
import TicketPage from "./TicketPage";

let mockRole = "agent";
const mockRuns = [
  {
    org_id: 1,
    run_id: "2026-12-31T04:00:00+00:00#run-2",
    ticket_id: 5,
    status: "drafted",
    model: "gemini-3.5-flash-lite",
    latency_ms: 420,
    steps: [
      { step: "triage", category: "it", priority: "high" },
      { step: "retrieve", chunk_ids: [11, 12], hit_count: 2 },
      { step: "decision", outcome: "drafted", sources: ["vpn.md"] },
    ],
    error: "",
    expires_at: 2000000000,
  },
];

vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return {
    ...actual,
    useMeQuery: () => ({
      data: {
        id: 1,
        email: "staff@test.com",
        organizations: [{ id: 1, membership_id: 2, name: "Acme", role: mockRole }],
      },
    }),
    useTicketQuery: () => ({
      data: {
        id: 5,
        title: "VPN broken",
        description: "Cannot connect",
        status: "open",
        priority: "high",
        created_at: "2026-12-31T00:00:00Z",
        team: null,
        assignee: null,
        created_by: 3,
        due_at: null,
      },
      isLoading: false,
    }),
    useCommentsQuery: () => ({ data: [] }),
    useMembersQuery: () => ({ data: [] }),
    useTeamsQuery: () => ({ data: [] }),
    useAddCommentMutation: () => [vi.fn(), { isLoading: false, error: undefined }],
    useUpdateTicketMutation: () => [vi.fn(), { error: undefined }],
  };
});

vi.mock("../aiApi", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../aiApi")>();
  return {
    ...actual,
    useAgentRunsQuery: (_arg: unknown, opts?: { skip?: boolean }) => ({
      data: opts?.skip ? undefined : mockRuns,
    }),
  };
});

function renderTicket() {
  const store = configureStore({
    reducer: { auth: authReducer, [api.reducerPath]: api.reducer, [aiApi.reducerPath]: aiApi.reducer },
    middleware: (getDefault) => getDefault().concat(api.middleware, aiApi.middleware),
  });
  return render(
    <Provider store={store}>
      <MemoryRouter initialEntries={["/tickets/5"]}>
        <Routes>
          <Route path="/tickets/:ticketId" element={<TicketPage />} />
        </Routes>
      </MemoryRouter>
    </Provider>,
  );
}

describe("TicketPage Agent history", () => {
  afterEach(() => {
    vi.clearAllMocks();
  });

  it("shows Agent history for staff", () => {
    mockRole = "agent";
    renderTicket();

    expect(screen.getByRole("heading", { name: "Agent history" })).toBeInTheDocument();
    expect(screen.getByText(/drafted/)).toBeInTheDocument();
    expect(screen.getByText(/chunks \[11, 12\]/)).toBeInTheDocument();
  });

  it("hides Agent history from regular members", () => {
    mockRole = "member";
    renderTicket();

    expect(screen.queryByRole("heading", { name: "Agent history" })).not.toBeInTheDocument();
  });
});
