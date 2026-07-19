import { SectionHeader, AnalyticsCard, ChartLegend, LoadingCard } from "@/components/common";
import { DistributionBarChart, FunnelVisualization, CredibilityDistributionChart, AnalyticsGrid } from "@/components/analytics";
import type { AnalyticsSummary } from "@/types/analytics";

interface AnalyticsSnapshotSectionProps {
  analytics?: AnalyticsSummary;
  loading?: boolean;
}

const TIER_LEGEND = [
  { label: "Tier 1", color: "var(--color-success)" },
  { label: "Tier 2", color: "var(--color-info)" },
  { label: "Tier 3", color: "var(--color-text-muted)" },
];

/** Dashboard Section 5 (04.md §14) — summary only; full analytics live on the Analytics page (Phase 9). */
export function AnalyticsSnapshotSection({ analytics, loading }: AnalyticsSnapshotSectionProps) {
  return (
    <section>
      <SectionHeader title="Analytics Snapshot" subtitle="Quick insight without leaving the dashboard." />
      <AnalyticsGrid className="mt-md">
        {loading || !analytics ? (
          <>
            <LoadingCard lines={4} />
            <LoadingCard lines={4} />
            <LoadingCard lines={4} />
            <LoadingCard lines={4} />
          </>
        ) : (
          <>
            <AnalyticsCard title="Source Distribution" description="Articles by publisher">
              <DistributionBarChart data={analytics.publisherDistribution} height={200} />
            </AnalyticsCard>
            <AnalyticsCard title="Deal Type Distribution" description="Accepted deals by type">
              <DistributionBarChart data={analytics.dealTypeDistribution} height={200} color="var(--color-ai)" />
            </AnalyticsCard>
            <AnalyticsCard
              title="Credibility Distribution"
              description="Tier spread across accepted deals"
              legend={<ChartLegend items={TIER_LEGEND} />}
            >
              <CredibilityDistributionChart data={analytics.credibilityDistribution} />
            </AnalyticsCard>
            <AnalyticsCard title="Pipeline Funnel" description="Reduction across every stage">
              <FunnelVisualization stages={analytics.pipelineFunnel} />
            </AnalyticsCard>
          </>
        )}
      </AnalyticsGrid>
    </section>
  );
}
