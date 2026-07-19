import { useQuery } from "@tanstack/react-query";
import { getDashboard } from "@/api";

/**
 * Server state for the Dashboard (06.md §13, §28). `getDashboard()` already returns mock
 * data via `shouldUseMocks()` — Phase 10 flips that switch without changing this hook's shape.
 * Cache duration matches 06.md §30 (30s).
 */
export function useDashboard() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: getDashboard,
    staleTime: 30_000,
  });
}
