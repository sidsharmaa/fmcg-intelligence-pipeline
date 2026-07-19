import type { ApiSuccessEnvelope } from "@/types/api";
import type { SettingsConfig, SettingsUpdate } from "@/types/settings";
import { apiClient, unwrap, shouldUseMocks } from "./client";
import { mockSettings } from "@/mocks/data";

let localSettings: SettingsConfig = { ...mockSettings };

export async function getSettings(): Promise<SettingsConfig> {
  if (shouldUseMocks()) return localSettings;
  const { data } =
    await apiClient.get<ApiSuccessEnvelope<SettingsConfig>>("/api/settings");
  return unwrap(data);
}

export async function updateSettings(
  update: SettingsUpdate,
): Promise<SettingsConfig> {
  if (shouldUseMocks()) {
    localSettings = { ...localSettings, ...update };
    return localSettings;
  }
  const { data } = await apiClient.put<ApiSuccessEnvelope<SettingsConfig>>(
    "/api/settings",
    update,
  );
  return unwrap(data);
}
