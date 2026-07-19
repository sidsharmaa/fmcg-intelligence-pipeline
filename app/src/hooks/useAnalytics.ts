import { useQuery } from "@tanstack/react-query";
import { getAnalytics } from "@/api";

/** Aggregate statistics — cache duration per 06.md §30 (5 minutes), background refresh 60s. */
export function useAnalytics() {
  return useQuery({
    queryKey: ["analytics"],
    queryFn: getAnalytics,
    staleTime: 5 * 60_000,
    refetchInterval: 60_000,
  });
}
