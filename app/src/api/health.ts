import type { ApiSuccessEnvelope } from "@/types/api";
import type { HealthData } from "@/types/dashboard";
import { apiClient, unwrap, shouldUseMocks } from "./client";
import { mockHealth } from "@/mocks/data";

export async function getHealth(): Promise<HealthData> {
  if (shouldUseMocks()) return mockHealth;
  const { data } = await apiClient.get<ApiSuccessEnvelope<HealthData>>("/api/health");
  return unwrap(data);
}
