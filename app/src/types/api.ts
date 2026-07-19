/** Shared API envelopes — docs/frontend/05.md */

export interface ApiSuccessEnvelope<T> {
  success: true;
  timestamp: string;
  version: string;
  data: T;
}

export interface ApiErrorBody {
  code: string;
  message: string;
  details?: string;
}

export interface ApiErrorEnvelope {
  success: false;
  error: ApiErrorBody;
}

export type ApiResponse<T> = ApiSuccessEnvelope<T> | ApiErrorEnvelope;

export type ExecutionStatus =
  | "Idle"
  | "Running"
  | "Completed"
  | "Failed"
  | "Cancelled";

export type PipelineStageName =
  | "raw"
  | "cleaned"
  | "keyword"
  | "llm"
  | "scored"
  | "newsletter";

export type StageStatus = "Pending" | "Running" | "Completed" | "Failed";

export type CredibilityLabel = "tier1" | "tier2" | "tier3";
