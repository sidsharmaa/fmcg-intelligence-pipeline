import { SectionHeader, Label, Input, HelperText, ErrorText, ToggleSwitch } from "@/components/common";

export interface PipelineConfigValues {
  days: number;
  topN: number;
  skipNewsApi: boolean;
  mockLlm: boolean;
}

interface PipelineConfigSectionProps {
  values: PipelineConfigValues;
  onChange: (values: PipelineConfigValues) => void;
  daysError?: string;
  topNError?: string;
}

/** Settings Section 1 — validation occurs immediately (04.md §71). */
export function PipelineConfigSection({ values, onChange, daysError, topNError }: PipelineConfigSectionProps) {
  return (
    <section className="rounded-lg border border-border bg-surface p-md shadow-card">
      <SectionHeader title="Pipeline Configuration" />
      <div className="mt-md grid gap-md sm:grid-cols-2">
        <div>
          <Label required htmlFor="settings-days">Days</Label>
          <Input
            id="settings-days"
            type="number"
            min={1}
            error={Boolean(daysError)}
            value={values.days}
            onChange={(event) => onChange({ ...values, days: Number(event.target.value) })}
          />
          {daysError ? <ErrorText>{daysError}</ErrorText> : <HelperText>Only articles from the last N days will be processed.</HelperText>}
        </div>
        <div>
          <Label required htmlFor="settings-top-n">Top N</Label>
          <Input
            id="settings-top-n"
            type="number"
            min={1}
            error={Boolean(topNError)}
            value={values.topN}
            onChange={(event) => onChange({ ...values, topN: Number(event.target.value) })}
          />
          {topNError ? <ErrorText>{topNError}</ErrorText> : <HelperText>Number of top deals included in the newsletter.</HelperText>}
        </div>
      </div>
      <div className="mt-md flex flex-col gap-sm">
        <ToggleSwitch
          label="Skip NewsAPI"
          checked={values.skipNewsApi}
          onChange={(event) => onChange({ ...values, skipNewsApi: event.target.checked })}
        />
        <ToggleSwitch
          label="Mock LLM"
          checked={values.mockLlm}
          onChange={(event) => onChange({ ...values, mockLlm: event.target.checked })}
        />
      </div>
    </section>
  );
}
