import type { DistributionItem } from "@/types/analytics";
import { cn } from "@/utils/cn";

interface CredibilityDistributionChartProps {
  data: DistributionItem[];
  className?: string;
}

const TIER_COLOR: Record<string, string> = {
  tier1: "var(--color-success)",
  tier2: "var(--color-info)",
  tier3: "var(--color-text-muted)",
};

/**
 * Stacked bar showing confidence spread — gauges are forbidden (02.md §79, 03.md §47).
 * Renders only the bar; pair with `ChartLegend` via `AnalyticsCard`'s `legend` slot (03.md §48) —
 * a chart should never own a second, duplicate legend.
 */
export function CredibilityDistributionChart({ data, className }: CredibilityDistributionChartProps) {
  const total = Math.max(
    1,
    data.reduce((sum, item) => sum + item.value, 0),
  );

  return (
    <div className={cn("flex h-6 w-full overflow-hidden rounded-sm", className)}>
      {data.map((item) => (
        <div
          key={item.label}
          style={{ width: `${(item.value / total) * 100}%`, backgroundColor: TIER_COLOR[item.label] ?? "var(--color-border-muted)" }}
          title={`${item.label}: ${item.value}`}
        />
      ))}
    </div>
  );
}
