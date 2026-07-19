import { useQuery } from "@tanstack/react-query";
import { getDownloads } from "@/api";

/** Generated artifact list — cache duration per 06.md §30 (30s). */
export function useDownloads() {
  return useQuery({
    queryKey: ["downloads"],
    queryFn: getDownloads,
    staleTime: 30_000,
  });
}
