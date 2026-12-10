import { create } from "zustand";

interface TicketFilters {
  search: string;
  status: string; // empty string means "any"
  priority: string;
  setSearch: (value: string) => void;
  setStatus: (value: string) => void;
  setPriority: (value: string) => void;
  reset: () => void;
}

const empty = { search: "", status: "", priority: "" };

export const useTicketFilters = create<TicketFilters>((set) => ({
  ...empty,
  setSearch: (search) => set({ search }),
  setStatus: (status) => set({ status }),
  setPriority: (priority) => set({ priority }),
  reset: () => set(empty),
}));
