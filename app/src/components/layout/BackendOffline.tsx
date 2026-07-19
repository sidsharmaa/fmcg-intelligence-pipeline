import { WifiOff } from "lucide-react";
import { Button } from "@/components/common";

interface BackendOfflineProps {
  onRetry: () => void;
}

/**
 * Full-page state shown when /api/health is unreachable (05.md §10, §79).
 * Execution actions stay disabled and no cached data is shown in place of live data
 * until connectivity returns — recoverable without a page reload.
 */
export function BackendOffline({ onRetry }: BackendOfflineProps) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-md bg-background p-xl text-center">
      <WifiOff size={40} strokeWidth={1.5} aria-hidden="true" className="text-danger" />
      <h1 className="text-page-title text-text-primary">Backend Offline</h1>
      <p className="max-w-sm text-body text-text-muted">
        The application can&apos;t reach the FMCG Deal Intelligence API. Execution controls are
        disabled until connectivity returns.
      </p>
      <Button variant="secondary" onClick={onRetry}>
        Retry Connection
      </Button>
    </div>
  );
}
