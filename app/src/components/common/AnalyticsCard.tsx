import type { ReactNode } from "react";
import { ChartHeader } from "./ChartHeader";
import { cn } from "@/utils/cn";

interface AnalyticsCardProps {
  title: string;
  description?: string;
  actions?: ReactNode;
  legend?: ReactNode;
  insight?: string;
  /** The chart itself. */
  children: ReactNode;
  className?: string;
}

/** Contains exactly one visualization — never two charts in one card (03.md §42, §48). */
export function AnalyticsCard({ title, description, actions, legend, insight, children, className }: AnalyticsCardProps) {
  return (
    <div className={cn("rounded-lg border border-border bg-surface p-md shadow-card", className)}>
      <ChartHeader title={title} description={description} actions={actions} />
      <div className="mt-md">{children}</div>
      {legend && <div className="mt-sm">{legend}</div>}
      {insight && <p className="mt-sm border-t border-border pt-sm text-body-sm text-text-muted">{insight}</p>}
    </div>
  );
}
