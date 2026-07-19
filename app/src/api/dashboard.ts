import type { ApiSuccessEnvelope } from "@/types/api";
import type { DashboardData } from "@/types/dashboard";
import { apiClient, unwrap, shouldUseMocks } from "./client";
import { mockDashboard } from "@/mocks/data";

export async function getDashboard(): Promise<DashboardData> {
  if (shouldUseMocks()) return mockDashboard;
  const { data } =
    await apiClient.get<ApiSuccessEnvelope<DashboardData>>("/api/dashboard");
  return unwrap(data);
}
