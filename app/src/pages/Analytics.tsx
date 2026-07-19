import { useMemo } from "react";
import { FileText, CheckCircle2, Percent, Clock, Award, Tags } from "lucide-react";
import { SectionHeader, KPIGrid, MetricCard, AnalyticsCard, ChartLegend, ErrorCard, DownloadPanel } from "@/components/common";
import { DistributionBarChart, CredibilityDistributionChart, FunnelVisualization, TimelineChart, AnalyticsGrid } from "@/components/analytics";
import { useAnalytics } from "@/hooks/useAnalytics";
import { useDownloads } from "@/hooks/useDownloads";
import { useDownload } from "@/hooks/useDownload";
import { getFriendlyError } from "@/api";
import { formatDuration } from "@/utils/formatDuration";

const TIER_LEGEND = [
  { label: "Tier 1", color: "var(--color-success)" },
  { label: "Tier 2", color: "var(--color-info)" },
  { label: "Tier 3", color: "var(--color-text-muted)" },
];

/** Macro-level patterns and distributions — no article-level data appears here (04.md §53-68). */
export function Analytics() {
  const { data, isLoading, isError, error, refetch } = useAnalytics();
  const { data: downloads } = useDownloads();
  const downloadFile = useDownload();

  const mostCommonTier = useMemo(() => {
    if (!data || data.credibilityDistribution.length === 0) return "—";
    return [...data.credibilityDistribution].sort((a, b) => b.value - a.value)[0].label;
  }, [data]);

  return (
    <div>
      <div>
        <h1 className="text-page-title text-text-primary">Analytics</h1>
        <p className="mt-xs text-body text-text-muted">Understand pipeline performance.</p>
      </div>

      <div className="mt-lg flex flex-col gap-2xl">
        {isError ? (
          <ErrorCard {...getFriendlyError(error)} onRetry={() => refetch()} />
        ) : (
          <>
            <section>
              <SectionHeader title="Executive Summary" />
              <KPIGrid className="mt-md">
                <MetricCard title="Total Articles" value={data?.executionMetrics.articlesProcessed ?? 0} icon={FileText} loading={isLoading} />
                <MetricCard title="Accepted Deals" value={data?.executionMetrics.dealsAccepted ?? 0} icon={CheckCircle2} loading={isLoading} />
                <MetricCard
                  title="Acceptance Rate"
                  value={data ? `${data.executionMetrics.acceptanceRate.toFixed(1)}%` : "—"}
                  icon={Percent}
                  loading={isLoading}
                />
                <MetricCard
                  title="Pipeline Runtime"
                  value={formatDuration(data?.executionMetrics.runtimeSeconds)}
                  icon={Clock}
                  loading={isLoading}
                />
                <MetricCard title="Most Common Tier" value={mostCommonTier} icon={Award} loading={isLoading} />
                <MetricCard title="Deal Types Observed" value={data?.dealTypeDistribution.length ?? 0} icon={Tags} loading={isLoading} />
              </KPIGrid>
            </section>

            <section>
              <SectionHeader title="Distributions" />
              <AnalyticsGrid className="mt-md">
                <AnalyticsCard title="Source Distribution" description="Articles by publisher">
                  <DistributionBarChart data={data?.publisherDistribution ?? []} />
                </AnalyticsCard>
                <AnalyticsCard title="Deal Type Distribution" description="Accepted deals by type">
                  <DistributionBarChart data={data?.dealTypeDistribution ?? []} color="var(--color-ai)" />
                </AnalyticsCard>
                <AnalyticsCard
                  title="Credibility Distribution"
                  description="Tier spread across accepted deals"
                  legend={<ChartLegend items={TIER_LEGEND} />}
                >
                  <CredibilityDistributionChart data={data?.credibilityDistribution ?? []} />
                </AnalyticsCard>
                <AnalyticsCard title="Pipeline Funnel" description="Reduction across every stage">
                  <FunnelVisualization stages={data?.pipelineFunnel ?? []} />
                </AnalyticsCard>
              </AnalyticsGrid>
            </section>

            <section>
              <SectionHeader title="Timeline" />
              <AnalyticsCard title="Publication Timeline" description="Article volume over the lookback window" className="mt-md">
                <TimelineChart data={data?.timeline ?? []} />
              </AnalyticsCard>
            </section>

            {downloads && downloads.files.length > 0 && (
              <section>
                <SectionHeader title="Export Analytics" />
                <DownloadPanel
                  files={downloads.files}
                  onDownload={downloadFile}
                  className="mt-md"
                />
              </section>
            )}
          </>
        )}
      </div>
    </div>
  );
}
