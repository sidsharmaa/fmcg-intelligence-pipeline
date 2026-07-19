import { useQuery } from "@tanstack/react-query";
import { getDeals } from "@/api";

/** Final accepted deals — cache duration per 06.md §30 (5 minutes). */
export function useDeals() {
  return useQuery({
    queryKey: ["deals"],
    queryFn: getDeals,
    staleTime: 5 * 60_000,
  });
}
