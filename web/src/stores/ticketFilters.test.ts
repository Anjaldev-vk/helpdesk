import { beforeEach, describe, expect, it } from "vitest";

import { useTicketFilters } from "./ticketFilters";

beforeEach(() => useTicketFilters.getState().reset());

describe("ticket filters", () => {
  it("updates one filter without touching the others", () => {
    useTicketFilters.getState().setStatus("open");
    const { status, priority, search } = useTicketFilters.getState();
    expect([status, priority, search]).toEqual(["open", "", ""]);
  });

  it("resets all filters", () => {
    const store = useTicketFilters.getState();
    store.setSearch("vpn");
    store.setStatus("open");
    store.setPriority("high");
    store.reset();
    const { status, priority, search } = useTicketFilters.getState();
    expect([status, priority, search]).toEqual(["", "", ""]);
  });
});
