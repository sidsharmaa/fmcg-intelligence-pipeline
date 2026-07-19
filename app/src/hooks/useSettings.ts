import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getSettings, updateSettings } from "@/api";
import type { SettingsConfig, SettingsUpdate } from "@/types/settings";

/** Current configuration — cached until explicitly invalidated (06.md §30). */
export function useSettings() {
  return useQuery({
    queryKey: ["settings"],
    queryFn: getSettings,
    staleTime: Infinity,
  });
}

/** Save mutation — never optimistic; waits for backend confirmation (06.md §38). */
export function useUpdateSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (update: SettingsUpdate) => updateSettings(update),
    onSuccess: (data: SettingsConfig) => {
      queryClient.setQueryData(["settings"], data);
    },
  });
}
