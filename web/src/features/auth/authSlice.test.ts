import { describe, expect, it } from "vitest";

import reducer, { loggedIn, loggedOut, tokensRefreshed } from "./authSlice";

const signedOut = { accessToken: null, refreshToken: null };

describe("authSlice", () => {
  it("stores both tokens on login", () => {
    const state = reducer(signedOut, loggedIn({ access: "a1", refresh: "r1" }));
    expect(state).toEqual({ accessToken: "a1", refreshToken: "r1" });
  });

  it("keeps the refresh token when only the access token is renewed", () => {
    const state = reducer(
      { accessToken: "old", refreshToken: "r1" },
      tokensRefreshed("new"),
    );
    expect(state).toEqual({ accessToken: "new", refreshToken: "r1" });
  });

  it("clears everything on logout", () => {
    const state = reducer({ accessToken: "a1", refreshToken: "r1" }, loggedOut());
    expect(state).toEqual(signedOut);
  });
});
