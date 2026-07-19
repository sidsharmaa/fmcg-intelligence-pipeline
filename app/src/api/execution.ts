import type { ApiSuccessEnvelope } from "@/types/api";
import type {
  DownloadsData,
  ExecutionStartResponse,
  ExecutionStatusData,
  LogsData,
} from "@/types/dashboard";
import { apiClient, unwrap, shouldUseMocks } from "./client";
import { mockDownloads, mockExecutionStatus, mockLogs } from "@/mocks/data";

export async function startExecution(
  params?: Record<string, unknown>,
): Promise<ExecutionStartResponse> {
  if (shouldUseMocks()) {
    return {
      executionId: `exec-mock-${Date.now()}`,
      status: "Running",
      estimatedStartTime: new Date().toISOString(),
    };
  }
  const { data } = await apiClient.post<ApiSuccessEnvelope<ExecutionStartResponse>>(
    "/api/execution/start",
    params ?? {},
  );
  return unwrap(data);
}

export async function getExecutionStatus(): Promise<ExecutionStatusData> {
  if (shouldUseMocks()) return mockExecutionStatus;
  const { data } = await apiClient.get<ApiSuccessEnvelope<ExecutionStatusData>>(
    "/api/execution/status",
  );
  return unwrap(data);
}

export async function getDownloads(): Promise<DownloadsData> {
  if (shouldUseMocks()) return mockDownloads;
  const { data } =
    await apiClient.get<ApiSuccessEnvelope<DownloadsData>>("/api/downloads");
  return unwrap(data);
}

export function getDownloadUrl(file: string): string {
  const base = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";
  return `${base}/api/download/${encodeURIComponent(file)}`;
}

/** Triggers a browser download for a generated artifact (05.md §25 Download Contract). */
export function triggerDownload(filename: string): void {
  if (shouldUseMocks()) return;
  const anchor = document.createElement("a");
  anchor.href = getDownloadUrl(filename);
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
}

export async function getLogs(): Promise<LogsData> {
  if (shouldUseMocks()) return mockLogs;
  const { data } = await apiClient.get<ApiSuccessEnvelope<LogsData>>("/api/logs");
  return unwrap(data);
}
