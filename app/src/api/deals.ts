import type { ApiSuccessEnvelope } from "@/types/api";
import type { DealsResponse } from "@/types/deal";
import { apiClient, unwrap, shouldUseMocks } from "./client";
import { mockDealsResponse } from "@/mocks/data";

export async function getDeals(): Promise<DealsResponse> {
  if (shouldUseMocks()) return mockDealsResponse;
  const { data } = await apiClient.get<ApiSuccessEnvelope<DealsResponse>>("/api/deals");
  return unwrap(data);
}
