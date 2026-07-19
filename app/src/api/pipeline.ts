import type { ApiSuccessEnvelope } from "@/types/api";
import type { PipelineStageData, PipelineSummary } from "@/types/pipeline";
import { apiClient, unwrap, shouldUseMocks } from "./client";
import { mockPipelineSummary, mockStageData } from "@/mocks/data";

export async function getPipeline(): Promise<PipelineSummary> {
  if (shouldUseMocks()) return mockPipelineSummary;
  const { data } =
    await apiClient.get<ApiSuccessEnvelope<PipelineSummary>>("/api/pipeline");
  return unwrap(data);
}

export async function getPipelineStage(stage: string): Promise<PipelineStageData> {
  if (shouldUseMocks()) return mockStageData(stage);
  const { data } = await apiClient.get<ApiSuccessEnvelope<PipelineStageData>>(
    `/api/pipeline/${stage}`,
  );
  return unwrap(data);
}
