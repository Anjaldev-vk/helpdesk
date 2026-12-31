import { configureStore } from "@reduxjs/toolkit";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "../api";
import authReducer from "../features/auth/authSlice";
import LoginPage from "../pages/LoginPage";

const mockGoogleLogin = vi.fn();

vi.mock("@react-oauth/google", () => ({
  GoogleLogin: ({
    onSuccess,
  }: {
    onSuccess: (response: { credential?: string }) => void;
  }) => (
    <button type="button" onClick={() => onSuccess({ credential: "google-id-token" })}>
      Continue with Google
    </button>
  ),
}));

vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return {
    ...actual,
    useGoogleLoginMutation: () => [mockGoogleLogin, { isError: false }],
  };
});

function renderLogin() {
  const store = configureStore({
    reducer: { auth: authReducer, [api.reducerPath]: api.reducer },
    middleware: (getDefault) => getDefault().concat(api.middleware),
  });
  return {
    store,
    ...render(
      <Provider store={store}>
        <MemoryRouter initialEntries={["/login"]}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/tickets" element={<p>tickets home</p>} />
          </Routes>
        </MemoryRouter>
      </Provider>,
    ),
  };
}

describe("GoogleAuthButton", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
    vi.clearAllMocks();
  });

  it("hides the Google login button when VITE_GOOGLE_CLIENT_ID is unset", () => {
    vi.stubEnv("VITE_GOOGLE_CLIENT_ID", "");
    renderLogin();

    expect(screen.queryByRole("button", { name: "Continue with Google" })).not.toBeInTheDocument();
    expect(screen.queryByText("or")).not.toBeInTheDocument();
  });

  it("logs in via googleLogin mutation and navigates to /tickets", async () => {
    vi.stubEnv("VITE_GOOGLE_CLIENT_ID", "test-client-id");
    mockGoogleLogin.mockReturnValue({
      unwrap: () => Promise.resolve({ access: "a1", refresh: "r1" }),
    });
    const { store } = renderLogin();
    const prefetchSpy = vi
      .spyOn(api.util, "prefetch")
      .mockReturnValue((() => {}) as never);

    await userEvent.click(screen.getByRole("button", { name: "Continue with Google" }));

    expect(mockGoogleLogin).toHaveBeenCalledWith({ credential: "google-id-token" });
    await waitFor(() => {
      expect(screen.getByText("tickets home")).toBeInTheDocument();
    });
    expect(store.getState().auth).toEqual({ accessToken: "a1", refreshToken: "r1" });
    expect(prefetchSpy).toHaveBeenCalledWith("me", undefined, { force: true });
    prefetchSpy.mockRestore();
  });
});
