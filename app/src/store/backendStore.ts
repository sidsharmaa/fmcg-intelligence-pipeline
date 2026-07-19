import { create } from "zustand";

interface BackendState {
  online: boolean;
  version: string | null;
  setOnline: (online: boolean) => void;
  setVersion: (version: string | null) => void;
}

export const useBackendStore = create<BackendState>((set) => ({
  online: true,
  version: null,
  setOnline: (online) => set({ online }),
  setVersion: (version) => set({ version }),
}));
