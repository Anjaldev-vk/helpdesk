import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import { Provider } from "react-redux";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { api } from "../api";
import authReducer from "../features/auth/authSlice";
import ProtectedRoute from "./ProtectedRoute";

vi.mock("../useOrgSocket", () => ({ useOrgSocket: vi.fn() }));
vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return { ...actual, useMeQuery: () => ({ data: undefined }) };
});

function renderAt(auth: { accessToken: string | null; refreshToken: string | null }) {
  const store = configureStore({
    reducer: { auth: authReducer, [api.reducerPath]: api.reducer },
    middleware: (getDefault) => getDefault().concat(api.middleware),
    preloadedState: { auth },
  });
  return render(
    <Provider store={store}>
      <MemoryRouter initialEntries={["/tickets"]}>
        <Routes>
          <Route path="/login" element={<p>login page</p>} />
          <Route element={<ProtectedRoute />}>
            <Route path="/tickets" element={<p>secret page</p>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </Provider>,
  );
}

describe("ProtectedRoute", () => {
  it("sends signed-out visitors to the login page", () => {
    renderAt({ accessToken: null, refreshToken: null });
    expect(screen.getByText("login page")).toBeInTheDocument();
    expect(screen.queryByText("secret page")).not.toBeInTheDocument();
  });

  it("shows protected routes when signed in with a refresh token", () => {
    renderAt({ accessToken: null, refreshToken: "r1" });
    expect(screen.getByText("secret page")).toBeInTheDocument();
    expect(screen.queryByText("login page")).not.toBeInTheDocument();
  });
});
