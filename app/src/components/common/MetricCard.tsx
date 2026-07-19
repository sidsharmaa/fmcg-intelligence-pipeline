import type { LucideIcon } from "lucide-react";
import { Skeleton } from "./Skeleton";
import { TrendIndicator, type TrendDirection } from "./TrendIndicator";
import { cn } from "@/utils/cn";

interface MetricCardProps {
  title: string;
  value: string | number;
  icon?: LucideIcon;
  trend?: { direction: TrendDirection; percent: number; comparisonLabel?: string };
  description?: string;
  loading?: boolean;
  onClick?: () => void;
  className?: string;
}

/** Displays exactly one KPI (03.md §35). Never includes buttons or filters. */
export function MetricCard({
  title,
  value,
  icon: IconComponent,
  trend,
  description,
  loading,
  onClick,
  className,
}: MetricCardProps) {
  if (loading) {
    return (
      <div className={cn("rounded-lg border border-border bg-surface p-md shadow-card", className)}>
        <Skeleton className="h-4 w-24" />
        <Skeleton className="mt-sm h-8 w-16" />
        <Skeleton className="mt-sm h-3 w-20" />
      </div>
    );
  }

  return (
    <div
      role={onClick ? "button" : undefined}
      tabIndex={onClick ? 0 : undefined}
      onClick={onClick}
      onKeyDown={
        onClick
          ? (event) => {
              if (event.key === "Enter" || event.key === " ") onClick();
            }
          : undefined
      }
      className={cn(
        "rounded-lg border border-border bg-surface p-md text-left shadow-card transition-shadow",
        onClick && "cursor-pointer hover:shadow-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
        className,
      )}
    >
      <div className="flex items-center justify-between">
        <p className="text-body-sm text-text-muted">{title}</p>
        {IconComponent && <IconComponent size={16} strokeWidth={2} aria-hidden="true" className="text-text-muted" />}
      </div>
      <p className="mt-xs text-page-title text-text-primary">{value}</p>
      {(trend || description) && (
        <div className="mt-xs flex items-center gap-sm">
          {trend && <TrendIndicator {...trend} />}
          {description && <span className="text-caption text-text-muted">{description}</span>}
        </div>
      )}
    </div>
  );
}
