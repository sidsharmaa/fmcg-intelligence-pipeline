import { useNavigate } from "react-router-dom";
import { SectionHeader, LoadingCard } from "@/components/common";
import { PipelineStageRow } from "@/components/pipeline";
import type { PipelineSummary } from "@/types/pipeline";

interface PipelineOverviewSectionProps {
  summary?: PipelineSummary;
  loading?: boolean;
}

/**
 * Dashboard Section 2 (04.md §11) — mirrors backend execution order.
 * Clicking a stage navigates to Pipeline Explorer with that stage pre-selected (07.md §9).
 */
export function PipelineOverviewSection({ summary, loading }: PipelineOverviewSectionProps) {
  const navigate = useNavigate();

  return (
    <section>
      <SectionHeader title="Pipeline Overview" subtitle="How the latest run moved through each stage." />
      <div className="mt-md">
        {loading || !summary ? (
          <LoadingCard lines={2} />
        ) : (
          <PipelineStageRow
            stages={summary.stages}
            onSelectStage={(stage) => navigate("/pipeline", { state: { stage } })}
          />
        )}
      </div>
    </section>
  );
}
