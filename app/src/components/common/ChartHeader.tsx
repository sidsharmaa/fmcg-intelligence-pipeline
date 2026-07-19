import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface ChartHeaderProps {
  title: string;
  description?: string;
  actions?: ReactNode;
  className?: string;
}

/** Standardizes every chart's title/description/actions region (03.md §43). */
export function ChartHeader({ title, description, actions, className }: ChartHeaderProps) {
  return (
    <div className={cn("flex items-start justify-between gap-sm", className)}>
      <div>
        <h3 className="text-card-heading text-text-primary">{title}</h3>
        {description && <p className="mt-[2px] text-caption text-text-muted">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-xs">{actions}</div>}
    </div>
  );
}
