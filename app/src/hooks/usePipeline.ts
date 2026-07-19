import { useQuery } from "@tanstack/react-query";
import { getPipeline, getPipelineStage } from "@/api";
import type { PipelineStageName } from "@/types/api";

/** Pipeline Summary — query key/cache per 06.md §28, §30. */
export function usePipeline() {
  return useQuery({
    queryKey: ["pipeline"],
    queryFn: getPipeline,
    staleTime: 30_000,
  });
}

/** One stage's records — parameterized query key extends, never replaces, the base key (06.md §28). */
export function usePipelineStage(stage: PipelineStageName | null) {
  return useQuery({
    queryKey: ["pipeline", stage],
    queryFn: () => getPipelineStage(stage as string),
    enabled: stage !== null,
  });
}
