import { create } from "zustand";

interface FeatureFlagState {
  flags: Record<string, boolean>;
  isEnabled: (flag: string) => boolean;
  setFlag: (flag: string, enabled: boolean) => void;
}

export const useFeatureFlagStore = create<FeatureFlagState>((set, get) => ({
  flags: {
    mockMode: true,
    showLogs: true,
  },
  isEnabled: (flag) => Boolean(get().flags[flag]),
  setFlag: (flag, enabled) =>
    set((state) => ({
      flags: { ...state.flags, [flag]: enabled },
    })),
}));
