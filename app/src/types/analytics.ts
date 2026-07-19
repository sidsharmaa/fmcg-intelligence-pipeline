export interface DistributionItem {
  label: string;
  value: number;
}

export interface FunnelStage {
  stage: string;
  count: number;
}

export interface TimelinePoint {
  date: string;
  count: number;
}

export interface AnalyticsSummary {
  publisherDistribution: DistributionItem[];
  dealTypeDistribution: DistributionItem[];
  credibilityDistribution: DistributionItem[];
  pipelineFunnel: FunnelStage[];
  executionMetrics: {
    runtimeSeconds: number;
    articlesProcessed: number;
    dealsAccepted: number;
    acceptanceRate: number;
  };
  timeline: TimelinePoint[];
}
