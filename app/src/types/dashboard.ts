import type { ExecutionStatus, PipelineStageName } from "./api";
import type { AnalyticsSummary } from "./analytics";
import type { Deal } from "./deal";
import type { PipelineSummary } from "./pipeline";

export interface NewsletterMetadata {
  title: string;
  generationTime: string | null;
  dealCount: number;
  availableFormats: string[];
  fileAvailability: Record<string, boolean>;
  generationStatus: "available" | "missing" | "generating";
}

export interface DashboardKpis {
  rawArticles: number;
  cleanedArticles: number;
  stepAPassed: number;
  llmPassed: number;
  finalDeals: number;
  pipelineRuntimeSeconds: number;
}

export interface DashboardData {
  pipelineStatus: ExecutionStatus;
  executionTimestamp: string | null;
  pipelineRuntimeSeconds: number;
  kpis: DashboardKpis;
  recentDeals: Deal[];
  analyticsSnapshot: AnalyticsSummary;
  newsletter: NewsletterMetadata;
  pipelineSummary: PipelineSummary;
}

export interface HealthData {
  backendStatus: "online" | "offline";
  applicationVersion: string;
  backendVersion: string;
  pipelineStatus: ExecutionStatus;
  uptimeSeconds: number;
}

export interface ExecutionStartResponse {
  executionId: string;
  status: ExecutionStatus;
  estimatedStartTime: string;
}

export interface ExecutionStatusData {
  executionId: string | null;
  currentStage: PipelineStageName | null;
  completedStages: PipelineStageName[];
  progressPercent: number;
  estimatedRemainingSeconds: number | null;
  status: ExecutionStatus;
  message: string;
}

export interface DownloadItem {
  format: string;
  filename: string;
  available: boolean;
  sizeBytes: number | null;
  generatedAt: string | null;
}

export interface DownloadsData {
  files: DownloadItem[];
  generationStatus: "available" | "missing" | "generating";
}

export interface LogEntry {
  timestamp: string;
  severity: "DEBUG" | "INFO" | "WARNING" | "ERROR";
  message: string;
  stage: string | null;
}

export interface LogsData {
  entries: LogEntry[];
}
