import type {
  CredibilityLabel,
  ExecutionStatus,
  PipelineStageName,
  StageStatus,
} from "./api";

export interface PipelineStageSummary {
  name: PipelineStageName;
  order: number;
  label: string;
  inputCount: number;
  outputCount: number;
  acceptanceRate: number;
  executionTimeSeconds: number;
  status: StageStatus;
  errorMessage?: string;
}

export interface PipelineSummary {
  pipelineName: string;
  executionId: string;
  runtimeSeconds: number;
  currentStage: PipelineStageName | null;
  currentStatus: ExecutionStatus;
  stages: PipelineStageSummary[];
  totalArticles: number;
  finalDeals: number;
  acceptanceRate: number;
  version: string;
  startedAt: string | null;
  completedAt: string | null;
}

export interface PipelineStageRecord {
  id: string;
  headline: string;
  publisher: string;
  publishedDate: string;
  status: "passed" | "rejected" | "merged";
  reason: string;
  credibility?: CredibilityLabel;
  url: string;
  companies?: string[];
  summary?: string;
  metadata?: Record<string, unknown>;
}

export interface PipelineStageData {
  stage: PipelineStageSummary;
  records: PipelineStageRecord[];
  counts: {
    total: number;
    passed: number;
    rejected: number;
  };
}
