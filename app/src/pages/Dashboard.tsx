import { Play } from "lucide-react";
import { Button, ErrorCard, EmptyStateCard } from "@/components/common";
import {
  KpiOverviewSection,
  PipelineOverviewSection,
  RecentDealsSection,
  NewsletterPreviewSection,
  AnalyticsSnapshotSection,
} from "@/components/dashboard";
import { useDashboard } from "@/hooks/useDashboard";
import { getFriendlyError } from "@/api";

/**
 * Executive landing page (04.md §7-20). Answers "what happened during the latest pipeline
 * execution?" within 30 seconds. Page-level composition only — no business logic here.
 */
export function Dashboard() {
  const { data, isLoading, isError, error, refetch } = useDashboard();
  const neverExecuted = !isLoading && !isError && data?.executionTimestamp == null;

  return (
    <div>
      <div>
        <h1 className="text-page-title text-text-primary">Dashboard</h1>
        <p className="mt-xs text-body text-text-muted">Executive overview of the latest pipeline execution.</p>
      </div>

      <div className="mt-lg">
        {isError ? (
          <ErrorCard {...getFriendlyError(error)} onRetry={() => refetch()} />
        ) : neverExecuted ? (
          <EmptyStateCard
            title="Welcome"
            description="Run your first pipeline to generate intelligence."
            action={<Button leftIcon={Play}>Run Pipeline</Button>}
          />
        ) : (
          <div className="flex flex-col gap-2xl">
            <KpiOverviewSection kpis={data?.kpis} loading={isLoading} />
            <PipelineOverviewSection summary={data?.pipelineSummary} loading={isLoading} />
            <RecentDealsSection deals={data?.recentDeals ?? []} loading={isLoading} />
            <NewsletterPreviewSection newsletter={data?.newsletter} loading={isLoading} />
            <AnalyticsSnapshotSection analytics={data?.analyticsSnapshot} loading={isLoading} />
          </div>
        )}
      </div>
    </div>
  );
}
