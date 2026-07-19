import { create } from "zustand";
import type { ExecutionStatus, PipelineStageName } from "@/types/api";

interface ExecutionState {
  status: ExecutionStatus;
  executionId: string | null;
  currentStage: PipelineStageName | null;
  progressPercent: number;
  message: string;
  setStatus: (status: ExecutionStatus) => void;
  setProgress: (payload: {
    executionId?: string | null;
    currentStage?: PipelineStageName | null;
    progressPercent?: number;
    message?: string;
    status?: ExecutionStatus;
  }) => void;
  reset: () => void;
}

const initial = {
  status: "Idle" as ExecutionStatus,
  executionId: null as string | null,
  currentStage: null as PipelineStageName | null,
  progressPercent: 0,
  message: "",
};

export const useExecutionStore = create<ExecutionState>((set) => ({
  ...initial,
  setStatus: (status) => set({ status }),
  setProgress: (payload) => set((state) => ({ ...state, ...payload })),
  reset: () => set(initial),
}));
