import { cn } from "@/utils/cn";

export interface ChartLegendItem {
  label: string;
  color: string;
}

interface ChartLegendProps {
  items: ChartLegendItem[];
  className?: string;
}

/** Always positioned below the chart, never floating (03.md §48). */
export function ChartLegend({ items, className }: ChartLegendProps) {
  return (
    <div className={cn("flex flex-wrap items-center gap-md", className)}>
      {items.map((item) => (
        <div key={item.label} className="flex items-center gap-xs text-caption text-text-muted">
          <span className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color }} aria-hidden="true" />
          {item.label}
        </div>
      ))}
    </div>
  );
}
