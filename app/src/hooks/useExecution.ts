import { useEffect, useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getExecutionStatus, getFriendlyError, startExecution } from "@/api";
import { useExecutionStore } from "@/store/executionStore";
import { useNotificationStore } from "@/store/notificationStore";

/**
 * Execution status — polled while a run is active; never cached during execution (06.md §30).
 * On completion, invalidates Dashboard, Pipeline, Deals, Analytics, Downloads in that order
 * per 06.md §31, §64 so the UI reflects the new run without a manual refresh. Notifications
 * fire only on status transitions (07.md §32), not on every poll tick.
 */
export function useExecutionStatus() {
  const queryClient = useQueryClient();
  const setProgress = useExecutionStore((state) => state.setProgress);
  const push = useNotificationStore((state) => state.push);
  const previousStatus = useRef<string | null>(null);

  const query = useQuery({
    queryKey: ["execution", "status"],
    queryFn: getExecutionStatus,
    refetchInterval: (q) => (q.state.data?.status === "Running" ? 2_000 : false),
    staleTime: 0,
  });

  useEffect(() => {
    if (!query.data) return;
    const { status, executionId, currentStage, progressPercent, message } = query.data;
    setProgress({ status, executionId, currentStage, progressPercent, message });

    const previous = previousStatus.current;
    previousStatus.current = status;
    if (previous === status) return;

    if (status === "Completed" && previous === "Running") {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      queryClient.invalidateQueries({ queryKey: ["pipeline"] });
      queryClient.invalidateQueries({ queryKey: ["deals"] });
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["downloads"] });
      push({ severity: "success", title: "Pipeline completed." });
    } else if (status === "Failed" && previous === "Running") {
      push({ severity: "error", title: "Execution failed.", description: message });
    }
  }, [query.data, queryClient, setProgress, push]);

  return query;
}

/** Starts a pipeline execution (05.md §39); returns 409 PIPELINE_RUNNING if one is already active. */
export function useStartExecution() {
  const queryClient = useQueryClient();
  const setStatus = useExecutionStore((state) => state.setStatus);
  const push = useNotificationStore((state) => state.push);

  return useMutation({
    mutationFn: (params?: Record<string, unknown>) => startExecution(params),
    onSuccess: (data) => {
      setStatus(data.status);
      queryClient.invalidateQueries({ queryKey: ["execution", "status"] });
      push({ severity: "info", title: "Pipeline started." });
    },
    onError: (error) => {
      const friendly = getFriendlyError(error);
      push({ severity: "error", title: friendly.title, description: friendly.description });
    },
  });
}
