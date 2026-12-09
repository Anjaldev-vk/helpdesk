import { createSlice, type PayloadAction } from "@reduxjs/toolkit";

export const REFRESH_KEY = "deskpilot_refresh";

function loadRefresh(): string | null {
  try {
    return localStorage.getItem(REFRESH_KEY);
  } catch {
    return null;
  }
}

interface AuthState {
  accessToken: string | null; // kept in memory only
  refreshToken: string | null;
}

const initialState: AuthState = { accessToken: null, refreshToken: loadRefresh() };

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    loggedIn(state, action: PayloadAction<{ access: string; refresh: string }>) {
      state.accessToken = action.payload.access;
      state.refreshToken = action.payload.refresh;
    },
    tokensRefreshed(state, action: PayloadAction<string>) {
      state.accessToken = action.payload;
    },
    loggedOut(state) {
      state.accessToken = null;
      state.refreshToken = null;
    },
  },
});

export const { loggedIn, tokensRefreshed, loggedOut } = authSlice.actions;
export default authSlice.reducer;
