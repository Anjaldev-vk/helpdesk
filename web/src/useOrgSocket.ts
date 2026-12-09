import { useEffect } from "react";
import { useStore } from "react-redux";

import { api } from "./api";
import { useAppDispatch } from "./hooks";
import type { RootState } from "./store";

export function useOrgSocket(orgId: number | undefined) {
  const dispatch = useAppDispatch();
  const store = useStore<RootState>();

  useEffect(() => {
    if (!orgId) return;
    let socket: WebSocket | null = null;
    let timer: number | undefined;
    let failures = 0;
    let stopped = false;

    function scheduleReconnect() {
      // Exponential backoff with jitter, capped at 30s
      const delay = Math.min(30_000, 1000 * 2 ** failures) + Math.random() * 500;
      failures += 1;
      timer = window.setTimeout(connect, delay);
    }

    function connect() {
      const token = store.getState().auth.accessToken; // read fresh on every attempt
      if (!token) {
        scheduleReconnect();
        return;
      }
      const scheme = window.location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${scheme}://${window.location.host}/ws/orgs/${orgId}/`);
      socket = ws;

      ws.onopen = () => ws.send(JSON.stringify({ type: "auth", token }));

      ws.onmessage = (event) => {
        let message: { type?: string; ticket_id?: number };
        try {
          message = JSON.parse(event.data);
        } catch {
          return;
        }
        if (message.type === "ready") {
          // After an outage we may have missed events, so refetch everything
          if (failures > 0) dispatch(api.util.invalidateTags(["Ticket", "Comment"]));
          failures = 0;
        } else if (message.type === "ticket" && typeof message.ticket_id === "number") {
          dispatch(
            api.util.invalidateTags(["Ticket", { type: "Comment", id: message.ticket_id }]),
          );
        }
      };

      ws.onclose = (event) => {
        if (stopped || socket !== ws) return;
        if (event.code === 4401) {
          // Token expired or rejected: an ordinary request triggers the refresh
          dispatch(api.endpoints.me.initiate(undefined, { forceRefetch: true })).unsubscribe();
        }
        scheduleReconnect();
      };
    }

    connect();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
      socket?.close();
    };
  }, [orgId, dispatch, store]);
}
