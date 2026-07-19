import { useQuery } from "@tanstack/react-query";
import { getLogs } from "@/api";

/** Execution logs — never cached during an active execution (06.md §30); safe default outside Phase 11. */
export function useLogs() {
  return useQuery({
    queryKey: ["logs"],
    queryFn: getLogs,
  });
}
