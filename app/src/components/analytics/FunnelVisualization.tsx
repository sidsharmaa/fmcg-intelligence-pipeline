import type { FunnelStage } from "@/types/analytics";
import { cn } from "@/utils/cn";

interface FunnelVisualizationProps {
  stages: FunnelStage[];
  className?: string;
}

/** Represents pipeline reduction — always vertical, never horizontal (03.md §44). Counts always visible. */
export function FunnelVisualization({ stages, className }: FunnelVisualizationProps) {
  const maxCount = Math.max(1, ...stages.map((stage) => stage.count));

  return (
    <div className={cn("flex flex-col gap-sm", className)}>
      {stages.map((stage, index) => {
        const widthPercent = Math.max(4, Math.round((stage.count / maxCount) * 100));
        const previous = stages[index - 1];
        const dropOff = previous ? previous.count - stage.count : null;

        return (
          <div key={stage.stage} className="flex items-center gap-sm">
            <span className="w-32 shrink-0 truncate text-caption text-text-muted">{stage.stage}</span>
            <div className="h-6 flex-1 rounded-sm bg-border-muted">
              <div className="h-full rounded-sm bg-accent transition-[width]" style={{ width: `${widthPercent}%` }} />
            </div>
            <span className="w-16 shrink-0 text-right text-body-sm font-medium text-text-primary">{stage.count}</span>
            <span className="w-16 shrink-0 text-right text-micro text-text-muted">{dropOff !== null ? `-${dropOff}` : ""}</span>
          </div>
        );
      })}
    </div>
  );
}
