import { configureStore } from "@reduxjs/toolkit";

import { aiApi } from "./aiApi";
import { api } from "./api";
import authReducer, { REFRESH_KEY } from "./features/auth/authSlice";

export const store = configureStore({
  reducer: {
    auth: authReducer,
    [api.reducerPath]: api.reducer,
    [aiApi.reducerPath]: aiApi.reducer,
  },
  middleware: (getDefault) => getDefault().concat(api.middleware, aiApi.middleware),
});

// Persist the refresh token outside the reducers
let lastRefresh = store.getState().auth.refreshToken;
store.subscribe(() => {
  const current = store.getState().auth.refreshToken;
  if (current === lastRefresh) return;
  lastRefresh = current;
  try {
    if (current) localStorage.setItem(REFRESH_KEY, current);
    else localStorage.removeItem(REFRESH_KEY);
  } catch {
    // storage can be unavailable (private mode); the session just won't survive a reload
  }
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
