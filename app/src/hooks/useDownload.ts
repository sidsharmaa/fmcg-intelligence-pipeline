import { triggerDownload } from "@/api";
import { useNotificationStore } from "@/store/notificationStore";
import type { DownloadItem } from "@/types/dashboard";

/**
 * Download click handler shared by Dashboard, Deal Intelligence, and Analytics
 * (07.md §33): validates availability before downloading, never a silent failure.
 */
export function useDownload() {
  const push = useNotificationStore((state) => state.push);

  return function downloadFile(file: DownloadItem) {
    if (!file.available) {
      push({
        severity: "error",
        title: "Download failed.",
        description: `${file.filename} isn't available yet.`,
      });
      return;
    }
    triggerDownload(file.filename);
    push({ severity: "success", title: "Download ready." });
  };
}
