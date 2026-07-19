import { create } from "zustand";

export type NotificationSeverity = "success" | "error" | "info" | "warning";

export interface AppNotification {
  id: string;
  title: string;
  description?: string;
  severity: NotificationSeverity;
  createdAt: string;
}

interface NotificationState {
  queue: AppNotification[];
  push: (notification: Omit<AppNotification, "id" | "createdAt">) => void;
  dismiss: (id: string) => void;
  clear: () => void;
}

export const useNotificationStore = create<NotificationState>((set) => ({
  queue: [],
  push: (notification) =>
    set((state) => ({
      queue: [
        ...state.queue,
        {
          ...notification,
          id: crypto.randomUUID(),
          createdAt: new Date().toISOString(),
        },
      ],
    })),
  dismiss: (id) =>
    set((state) => ({
      queue: state.queue.filter((n) => n.id !== id),
    })),
  clear: () => set({ queue: [] }),
}));
