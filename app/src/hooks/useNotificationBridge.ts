import { useEffect, useState } from "react";
import { toast } from "sonner";
import { useNotificationStore, type AppNotification } from "@/store/notificationStore";

/** Actionable errors stay visible until dismissed; everything else auto-dismisses (07.md §32). */
const PERSISTENT_TITLES = new Set(["Execution failed.", "Backend unavailable."]);

/**
 * Bridges `notificationStore`'s queue to sonner's imperative toast API and a
 * screen-reader live region. The store is a dispatch mechanism only — sonner
 * owns the visible queue/auto-dismiss from the moment a toast is shown.
 */
export function useNotificationBridge(): string {
  const queue = useNotificationStore((state) => state.queue);
  const dismiss = useNotificationStore((state) => state.dismiss);
  const [liveMessage, setLiveMessage] = useState("");

  useEffect(() => {
    if (queue.length === 0) return;

    queue.forEach((notification: AppNotification) => {
      const persistent = PERSISTENT_TITLES.has(notification.title);
      toast[notification.severity](notification.title, {
        description: notification.description,
        duration: persistent ? Infinity : undefined,
      });
      dismiss(notification.id);
    });

    const last = queue[queue.length - 1];
    setLiveMessage(`${last.title}${last.description ? ` ${last.description}` : ""}`);
  }, [queue, dismiss]);

  return liveMessage;
}
