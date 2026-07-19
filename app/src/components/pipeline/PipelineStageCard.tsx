import type { PipelineStageSummary } from "@/types/pipeline";
import { StatusBadge, type StatusValue } from "@/components/common/StatusBadge";
import { cn } from "@/utils/cn";

interface PipelineStageCardProps {
  stage: PipelineStageSummary;
  selected?: boolean;
  onSelect?: () => void;
  className?: string;
}

/** Represents one processing stage — used only inside Pipeline Explorer / Dashboard (03.md §37). */
export function PipelineStageCard({ stage, selected, onSelect, className }: PipelineStageCardProps) {
  const acceptancePercent =
    stage.acceptanceRate <= 1 ? Math.round(stage.acceptanceRate * 100) : Math.round(stage.acceptanceRate);
  const isFailed = stage.status === "Failed";

  return (
    <div
      className={cn(
        "flex min-w-[160px] flex-col gap-xs rounded-lg border bg-surface p-sm shadow-card transition-colors",
        isFailed
          ? "border-danger/50"
          : selected
            ? "border-accent ring-1 ring-accent"
            : "border-border hover:border-accent/50",
        className,
      )}
    >
      <button
        type="button"
        onClick={onSelect}
        aria-pressed={selected}
        className={cn("flex flex-col gap-xs text-left", !onSelect && "cursor-default")}
      >
        <div className="flex items-center justify-between gap-sm">
          <span className="truncate text-body-sm font-medium text-text-primary">{stage.label}</span>
          <StatusBadge status={stage.status as StatusValue} />
        </div>
        <div className="flex items-baseline gap-xs text-caption text-text-muted">
          <span className="text-card-heading text-text-primary">{stage.outputCount}</span>
          <span>/ {stage.inputCount} in</span>
        </div>
        <div className="flex items-center justify-between text-micro text-text-muted">
          <span>{acceptancePercent}% acceptance</span>
          <span>{stage.executionTimeSeconds}s</span>
        </div>
      </button>
      {isFailed && (
        <details className="mt-xs">
          <summary className="cursor-pointer text-micro text-danger">Error details</summary>
          <p className="mt-xs text-micro text-text-muted">
            {stage.errorMessage ?? "This stage failed. See Logs for details."}
          </p>
        </details>
      )}
    </div>
  );
}
