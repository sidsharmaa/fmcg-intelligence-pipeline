import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, ChevronDown } from "lucide-react";
import { ProgressBar } from "@/components/common/ProgressBar";
import { Button } from "@/components/common/Button";
import type { ExecutionStatus, PipelineStageName } from "@/types/api";
import { cn } from "@/utils/cn";

interface ExecutionBannerProps {
  status: ExecutionStatus;
  currentStage?: PipelineStageName | null;
  progressPercent?: number;
  message?: string;
  dealCount?: number;
  downloadsReady?: boolean;
  onRetry?: () => void;
  onViewLogs?: () => void;
  className?: string;
}

const MINIMIZE_DELAY_MS = 6_000;

/** Displays pipeline execution state; pinned near top (03.md §64, 07.md §25). */
export function ExecutionBanner({
  status,
  currentStage,
  progressPercent,
  message,
  dealCount,
  downloadsReady,
  onRetry,
  onViewLogs,
  className,
}: ExecutionBannerProps) {
  const [minimized, setMinimized] = useState(false);

  useEffect(() => {
    if (status !== "Completed") {
      setMinimized(false);
      return;
    }
    const timer = setTimeout(() => setMinimized(true), MINIMIZE_DELAY_MS);
    return () => clearTimeout(timer);
  }, [status]);

  if (status === "Idle") return null;

  const isRunning = status === "Running";
  const isFailed = status === "Failed";
  const isCompleted = status === "Completed";

  if (isCompleted && minimized) {
    return (
      <button
        type="button"
        onClick={() => setMinimized(false)}
        className={cn(
          "flex items-center gap-xs rounded-full border border-success/30 bg-success-soft px-sm py-[2px] text-micro font-medium text-success",
          "transition-colors hover:bg-success-soft/80",
          className,
        )}
      >
        <CheckCircle2 size={12} aria-hidden="true" />
        Pipeline completed
        <ChevronDown size={12} aria-hidden="true" />
      </button>
    );
  }

  return (
    <div
      role="status"
      className={cn(
        "flex flex-col gap-sm rounded-lg border p-md shadow-card",
        isFailed
          ? "border-danger/30 bg-danger-soft"
          : isCompleted
            ? "border-success/30 bg-success-soft"
            : "border-info/30 bg-info-soft",
        className,
      )}
    >
      <div className="flex items-center gap-sm">
        {isRunning && <Loader2 size={18} className="animate-spin text-info" aria-hidden="true" />}
        {isCompleted && <CheckCircle2 size={18} className="text-success" aria-hidden="true" />}
        {isFailed && <AlertTriangle size={18} className="text-danger" aria-hidden="true" />}
        <div className="flex-1">
          <p className="text-body-sm font-medium text-text-primary">
            {isRunning && `Running${currentStage ? ` — ${currentStage}` : ""}`}
            {isCompleted && "Pipeline completed"}
            {isFailed && "Pipeline failed"}
          </p>
          {isCompleted ? (
            <p className="text-caption text-text-muted">
              {typeof dealCount === "number" && `${dealCount} deal${dealCount === 1 ? "" : "s"} generated`}
              {typeof dealCount === "number" && downloadsReady !== undefined && " · "}
              {downloadsReady !== undefined && (downloadsReady ? "Downloads ready" : "Downloads generating")}
            </p>
          ) : (
            message && <p className="text-caption text-text-muted">{message}</p>
          )}
        </div>
        {isFailed && (
          <div className="flex gap-xs">
            {onViewLogs && (
              <Button variant="ghost" size="sm" onClick={onViewLogs}>
                View logs
              </Button>
            )}
            {onRetry && (
              <Button variant="secondary" size="sm" onClick={onRetry}>
                Retry
              </Button>
            )}
          </div>
        )}
      </div>
      {isRunning && <ProgressBar value={progressPercent} label="Pipeline execution progress" />}
    </div>
  );
}
