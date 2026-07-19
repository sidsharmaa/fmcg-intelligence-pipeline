import type { DistributionItem } from "@/types/analytics";
import { cn } from "@/utils/cn";

interface DistributionBarChartProps {
  data: DistributionItem[];
  height?: number;
  color?: string;
}

/**
 * Generic horizontal distribution bar — descending, top contributors first (03.md §46).
 * Reused for Source Distribution (03.md §46) and Deal Type Distribution (04.md §58); both
 * are the same visual pattern over `DistributionItem[]`, so one component serves both rather
 * than duplicating near-identical charts (08.md §41 reusability rule).
 *
 * Implemented as CSS bars rather than a Recharts `BarChart` — matches the same technique used
 * in `FunnelVisualization`/`CredibilityDistributionChart`, avoiding a Recharts v2 + React 19
 * rendering incompatibility where `<Bar>` rectangles fail to paint.
 */
export function DistributionBarChart({ data, height, color = "var(--color-accent)" }: DistributionBarChartProps) {
  const sorted = [...data].sort((a, b) => b.value - a.value);
  const maxValue = Math.max(1, ...sorted.map((item) => item.value));

  return (
    <div
      className={cn("flex flex-col gap-sm", height && "overflow-y-auto pr-xs")}
      style={height ? { maxHeight: height } : undefined}
    >
      {sorted.map((item) => {
        const widthPercent = Math.max(4, Math.round((item.value / maxValue) * 100));

        return (
          <div key={item.label} className="flex items-center gap-sm" title={`${item.label}: ${item.value}`}>
            <span className="w-28 shrink-0 truncate text-caption text-text-muted">{item.label}</span>
            <div className="h-5 flex-1 rounded-sm bg-border-muted">
              <div
                className="h-full rounded-sm transition-[width]"
                style={{ width: `${widthPercent}%`, backgroundColor: color }}
              />
            </div>
            <span className="w-8 shrink-0 text-right text-body-sm font-medium text-text-primary">{item.value}</span>
          </div>
        );
      })}
    </div>
  );
}
