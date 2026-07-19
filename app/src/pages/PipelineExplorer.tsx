import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { ChevronDown, ChevronUp } from "lucide-react";
import { SectionHeader, ErrorCard, EmptyStateCard, LoadingCard } from "@/components/common";
import { PipelineStageRow, LogViewer } from "@/components/pipeline";
import { StageOverview } from "@/components/pipeline/StageOverview";
import { StageDataTable } from "@/components/pipeline/StageDataTable";
import { usePipeline, usePipelineStage } from "@/hooks/usePipeline";
import { useLogs } from "@/hooks/useLogs";
import { getFriendlyError } from "@/api";
import type { PipelineStageName } from "@/types/api";

/**
 * The transparency layer — explains how every result was produced (04.md §21-36).
 * Page-level composition: stage selection + data fetching only.
 */
export function PipelineExplorer() {
  const location = useLocation();
  const preselected = (location.state as { stage?: PipelineStageName } | null)?.stage ?? null;

  const { data: summary, isLoading: summaryLoading, isError: summaryError, error: summaryErrorObj, refetch: refetchSummary } = usePipeline();
  const [selectedStage, setSelectedStage] = useState<PipelineStageName | null>(preselected);
  const [logsOpen, setLogsOpen] = useState(false);
  const { data: logs } = useLogs();

  // Default selection: latest completed stage (04.md §25).
  useEffect(() => {
    if (selectedStage || !summary) return;
    const reversed = [...summary.stages].reverse();
    const latestCompleted = reversed.find((stage) => stage.status === "Completed");
    setSelectedStage(latestCompleted?.name ?? summary.stages[summary.stages.length - 1]?.name ?? null);
  }, [summary, selectedStage]);

  const {
    data: stageData,
    isLoading: stageLoading,
    isError: stageError,
    error: stageErrorObj,
    refetch: refetchStage,
  } = usePipelineStage(selectedStage);

  return (
    <div>
      <div>
        <h1 className="text-page-title text-text-primary">Pipeline Explorer</h1>
        <p className="mt-xs text-body text-text-muted">Understand every processing stage.</p>
      </div>

      <div className="mt-lg flex flex-col gap-2xl">
        {summaryError ? (
          <ErrorCard {...getFriendlyError(summaryErrorObj)} onRetry={() => refetchSummary()} />
        ) : !summaryLoading && summary && summary.totalArticles === 0 ? (
          <EmptyStateCard title="No pipeline data" description="Run the pipeline to generate intelligence." />
        ) : (
          <>
            <section>
              <SectionHeader title="Pipeline Summary" />
              {summaryLoading || !summary ? (
                <LoadingCard lines={2} className="mt-md" />
              ) : (
                <PipelineStageRow stages={summary.stages} selectedStage={selectedStage} onSelectStage={setSelectedStage} className="mt-md" />
              )}
            </section>

            {stageError ? (
              <ErrorCard {...getFriendlyError(stageErrorObj)} onRetry={() => refetchStage()} />
            ) : stageLoading || !stageData ? (
              <LoadingCard lines={4} />
            ) : (
              <>
                <StageOverview stage={stageData.stage} />
                <StageDataTable records={stageData.records} />
              </>
            )}

            <section>
              <button
                type="button"
                onClick={() => setLogsOpen((value) => !value)}
                aria-expanded={logsOpen}
                className="flex items-center gap-xs text-body-sm font-medium text-text-primary hover:text-accent"
              >
                {logsOpen ? <ChevronUp size={14} aria-hidden="true" /> : <ChevronDown size={14} aria-hidden="true" />}
                Logs
              </button>
              {logsOpen && <LogViewer entries={logs?.entries ?? []} className="mt-sm" />}
            </section>
          </>
        )}
      </div>
    </div>
  );
}
