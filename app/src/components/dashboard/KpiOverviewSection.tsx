import { Layers, Filter, FileText, Sparkles, Award, Clock } from "lucide-react";
import { SectionHeader, KPIGrid, MetricCard } from "@/components/common";
import type { DashboardKpis } from "@/types/dashboard";
import { formatDuration } from "@/utils/formatDuration";

interface KpiOverviewSectionProps {
  kpis?: DashboardKpis;
  loading?: boolean;
}

/** Dashboard Section 1 (04.md §10) — informational only, no actions, max 6 cards. */
export function KpiOverviewSection({ kpis, loading }: KpiOverviewSectionProps) {
  return (
    <section>
      <SectionHeader title="KPI Overview" />
      <KPIGrid className="mt-md">
        <MetricCard title="Raw Articles" value={kpis?.rawArticles ?? 0} icon={Layers} loading={loading} />
        <MetricCard title="Cleaned Articles" value={kpis?.cleanedArticles ?? 0} icon={Filter} loading={loading} />
        <MetricCard title="Step A Passed" value={kpis?.stepAPassed ?? 0} icon={FileText} loading={loading} />
        <MetricCard title="LLM Passed" value={kpis?.llmPassed ?? 0} icon={Sparkles} loading={loading} />
        <MetricCard title="Final Deals" value={kpis?.finalDeals ?? 0} icon={Award} loading={loading} />
        <MetricCard
          title="Pipeline Runtime"
          value={formatDuration(kpis?.pipelineRuntimeSeconds)}
          icon={Clock}
          loading={loading}
        />
      </KPIGrid>
    </section>
  );
}
