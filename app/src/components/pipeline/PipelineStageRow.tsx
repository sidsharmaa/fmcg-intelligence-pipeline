import { PipelineStageCard } from "./PipelineStageCard";
import { PipelineConnector } from "./PipelineConnector";
import type { PipelineStageSummary } from "@/types/pipeline";
import type { PipelineStageName, StageStatus } from "@/types/api";
import { cn } from "@/utils/cn";

interface PipelineStageRowProps {
  stages: PipelineStageSummary[];
  selectedStage?: PipelineStageName | null;
  onSelectStage?: (stage: PipelineStageName) => void;
  className?: string;
}

const CONNECTOR_STATE: Record<StageStatus, "idle" | "running" | "completed" | "failed"> = {
  Pending: "idle",
  Running: "running",
  Completed: "completed",
  Failed: "failed",
};

/**
 * Shared responsive stage row — desktop/tablet horizontal, mobile vertical (04.md §18, §34).
 * Used by the Dashboard's Pipeline Overview and Pipeline Explorer's Stage Navigation so the
 * responsive layout rule is implemented once (08.md §41 reusability rule).
 */
export function PipelineStageRow({ stages, selectedStage, onSelectStage, className }: PipelineStageRowProps) {
  return (
    <div className={cn("flex flex-col gap-xs sm:flex-row sm:items-center sm:gap-xs sm:overflow-x-auto sm:pb-xs", className)}>
      {stages.map((stage, index) => (
        <div key={stage.name} className="flex flex-col sm:shrink-0 sm:flex-row sm:items-center">
          {index > 0 && <PipelineConnector state={CONNECTOR_STATE[stage.status]} className="rotate-90 sm:rotate-0" />}
          <PipelineStageCard
            stage={stage}
            selected={selectedStage === stage.name}
            onSelect={onSelectStage ? () => onSelectStage(stage.name) : undefined}
          />
        </div>
      ))}
    </div>
  );
}
