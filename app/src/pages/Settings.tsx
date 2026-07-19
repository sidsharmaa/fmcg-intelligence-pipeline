import { useEffect, useState } from "react";
import { RotateCcw, Save } from "lucide-react";
import {
  SectionHeader,
  Label,
  Select,
  RadioGroup,
  Button,
  ConfirmationDialog,
  ErrorCard,
  LoadingCard,
} from "@/components/common";
import { PipelineConfigSection, OutputConfigSection } from "@/components/settings";
import { useSettings, useUpdateSettings } from "@/hooks/useSettings";
import { useThemeStore } from "@/store";
import { useNotificationStore } from "@/store/notificationStore";
import { getFriendlyError } from "@/api";
import type { SettingsConfig } from "@/types/settings";

interface FormValues {
  days: number;
  topN: number;
  skipNewsApi: boolean;
  mockLlm: boolean;
  llmModel: string;
  outputDir: string;
  newsletterDir: string;
}

function toFormValues(config: SettingsConfig): FormValues {
  return {
    days: config.days,
    topN: config.topN,
    skipNewsApi: config.skipNewsApi,
    mockLlm: config.mockLlm,
    llmModel: config.llmModel,
    outputDir: config.outputDir,
    newsletterDir: config.newsletterDir,
  };
}

/** Configures pipeline execution only — intentionally simple, never an admin portal (04.md §69-81). */
export function Settings() {
  const { data, isLoading, isError, error, refetch } = useSettings();
  const updateMutation = useUpdateSettings();
  const theme = useThemeStore((state) => state.theme);
  const setTheme = useThemeStore((state) => state.setTheme);
  const push = useNotificationStore((state) => state.push);

  const [form, setForm] = useState<FormValues | null>(null);
  const [resetDialogOpen, setResetDialogOpen] = useState(false);

  useEffect(() => {
    if (data && !form) setForm(toFormValues(data));
  }, [data, form]);

  const dirty = Boolean(data && form && JSON.stringify(form) !== JSON.stringify(toFormValues(data)));

  const daysError =
    data && form && (form.days < data.validation.daysMin || form.days > data.validation.daysMax)
      ? `Must be between ${data.validation.daysMin} and ${data.validation.daysMax}.`
      : undefined;
  const topNError =
    data && form && (form.topN < data.validation.topNMin || form.topN > data.validation.topNMax)
      ? `Must be between ${data.validation.topNMin} and ${data.validation.topNMax}.`
      : undefined;
  const hasErrors = Boolean(daysError || topNError);

  async function handleSave() {
    if (!form || hasErrors) return;
    try {
      await updateMutation.mutateAsync(form);
      push({ severity: "success", title: "Settings saved." });
    } catch (saveError) {
      const friendly = getFriendlyError(saveError);
      push({ severity: "error", title: friendly.title, description: friendly.description });
    }
  }

  function handleResetConfirmed() {
    if (!data || !form) return;
    setForm({ ...form, days: data.defaults.days, topN: data.defaults.topN, llmModel: data.defaults.llmModel });
    setResetDialogOpen(false);
  }

  return (
    <div>
      <div>
        <h1 className="text-page-title text-text-primary">Settings</h1>
        <p className="mt-xs text-body text-text-muted">Configure pipeline execution.</p>
      </div>

      <div className="mt-lg flex flex-col gap-lg">
        {isError ? (
          <ErrorCard {...getFriendlyError(error)} onRetry={() => refetch()} />
        ) : isLoading || !data || !form ? (
          <LoadingCard lines={6} />
        ) : (
          <>
            <PipelineConfigSection
              values={{ days: form.days, topN: form.topN, skipNewsApi: form.skipNewsApi, mockLlm: form.mockLlm }}
              onChange={(values) => setForm({ ...form, ...values })}
              daysError={daysError}
              topNError={topNError}
            />

            <section className="rounded-lg border border-border bg-surface p-md shadow-card">
              <SectionHeader title="Execution Configuration" />
              <div className="mt-md max-w-xs">
                <Label htmlFor="settings-model">Model</Label>
                <Select
                  value={form.llmModel}
                  onChange={(llmModel) => setForm({ ...form, llmModel })}
                  options={data.supportedModels.map((model) => ({ value: model, label: model }))}
                  aria-label="LLM model"
                />
              </div>
            </section>

            <OutputConfigSection
              values={{ outputDir: form.outputDir, newsletterDir: form.newsletterDir }}
              onChange={(values) => setForm({ ...form, ...values })}
            />

            <section className="rounded-lg border border-border bg-surface p-md shadow-card">
              <SectionHeader title="Appearance" />
              <div className="mt-md">
                <RadioGroup
                  name="theme"
                  value={theme}
                  onChange={(value) => setTheme(value as "light" | "dark" | "system")}
                  options={[
                    { value: "light", label: "Light" },
                    { value: "dark", label: "Dark" },
                    { value: "system", label: "System" },
                  ]}
                />
              </div>
            </section>

            <div className="flex items-center gap-sm">
              <Button leftIcon={Save} onClick={handleSave} loading={updateMutation.isPending} disabled={!dirty || hasErrors}>
                Save Settings
              </Button>
              <Button variant="secondary" leftIcon={RotateCcw} onClick={() => setResetDialogOpen(true)}>
                Reset to Defaults
              </Button>
            </div>
          </>
        )}
      </div>

      <ConfirmationDialog
        open={resetDialogOpen}
        title="Reset to defaults?"
        description="This restores Days, Top N, and Model to their default values. Output paths and toggles are not affected."
        confirmLabel="Reset"
        danger
        onConfirm={handleResetConfirmed}
        onCancel={() => setResetDialogOpen(false)}
      />
    </div>
  );
}
