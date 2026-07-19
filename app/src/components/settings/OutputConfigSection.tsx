import { SectionHeader, Label, Input, HelperText } from "@/components/common";

export interface OutputConfigValues {
  outputDir: string;
  newsletterDir: string;
}

interface OutputConfigSectionProps {
  values: OutputConfigValues;
  onChange: (values: OutputConfigValues) => void;
}

/** Settings Section 3 — export destinations (04.md §73). */
export function OutputConfigSection({ values, onChange }: OutputConfigSectionProps) {
  return (
    <section className="rounded-lg border border-border bg-surface p-md shadow-card">
      <SectionHeader title="Output Configuration" />
      <div className="mt-md grid gap-md sm:grid-cols-2">
        <div>
          <Label htmlFor="settings-output-dir">Output Directory</Label>
          <Input
            id="settings-output-dir"
            value={values.outputDir}
            onChange={(event) => onChange({ ...values, outputDir: event.target.value })}
          />
          <HelperText>Where intermediate JSON/CSV artifacts are written.</HelperText>
        </div>
        <div>
          <Label htmlFor="settings-newsletter-dir">Newsletter Directory</Label>
          <Input
            id="settings-newsletter-dir"
            value={values.newsletterDir}
            onChange={(event) => onChange({ ...values, newsletterDir: event.target.value })}
          />
          <HelperText>Where the generated newsletter files are written.</HelperText>
        </div>
      </div>
    </section>
  );
}
