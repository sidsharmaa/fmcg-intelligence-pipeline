import { Inbox, CheckCircle2, XCircle, Percent, Clock } from "lucide-react";
import { SectionHeader, KPIGrid, MetricCard } from "@/components/common";
import type { PipelineStageSummary } from "@/types/pipeline";
import type { PipelineStageName } from "@/types/api";
import { formatDuration } from "@/utils/formatDuration";

const STAGE_DESCRIPTION: Record<PipelineStageName, string> = {
  raw: "All articles fetched from NewsAPI, GNews, and RSS feeds before any cleaning.",
  cleaned: "Exact and near-duplicate articles removed; one representative kept per story.",
  keyword: "Rule-based pass requiring a deal keyword and an FMCG keyword or company name.",
  llm: "LLM confirmation that the article is genuinely about an FMCG deal.",
  scored: "Credibility tier assigned to every article that passed relevance.",
  newsletter: "Final deals summarized and assembled into the newsletter.",
};

interface StageOverviewProps {
  stage: PipelineStageSummary;
  loading?: boolean;
}

/** Pipeline Explorer Section 2 — high-level detail for the selected stage (04.md §25). */
export function StageOverview({ stage, loading }: StageOverviewProps) {
  const acceptancePercent =
    stage.acceptanceRate <= 1 ? Math.round(stage.acceptanceRate * 100) : Math.round(stage.acceptanceRate);
  const rejected = Math.max(0, stage.inputCount - stage.outputCount);

  return (
    <section>
      <SectionHeader title={stage.label} subtitle={STAGE_DESCRIPTION[stage.name]} />
      <KPIGrid className="mt-md">
        <MetricCard title="Articles Received" value={stage.inputCount} icon={Inbox} loading={loading} />
        <MetricCard title="Articles Passed" value={stage.outputCount} icon={CheckCircle2} loading={loading} />
        <MetricCard title="Articles Rejected" value={rejected} icon={XCircle} loading={loading} />
        <MetricCard title="Acceptance Rate" value={`${acceptancePercent}%`} icon={Percent} loading={loading} />
        <MetricCard
          title="Processing Duration"
          value={formatDuration(stage.executionTimeSeconds)}
          icon={Clock}
          loading={loading}
        />
      </KPIGrid>
    </section>
  );
}
