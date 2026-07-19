import type { ApiSuccessEnvelope } from "@/types/api";
import type { AnalyticsSummary } from "@/types/analytics";
import { apiClient, unwrap, shouldUseMocks } from "./client";
import { mockAnalytics } from "@/mocks/data";

export async function getAnalytics(): Promise<AnalyticsSummary> {
  if (shouldUseMocks()) return mockAnalytics;
  const { data } =
    await apiClient.get<ApiSuccessEnvelope<AnalyticsSummary>>("/api/analytics");
  return unwrap(data);
}
