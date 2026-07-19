import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface SectionHeaderProps {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  className?: string;
}

/** Every major section begins with one of these (03.md §60). */
export function SectionHeader({ title, subtitle, actions, className }: SectionHeaderProps) {
  return (
    <div className={cn("flex items-start justify-between gap-md", className)}>
      <div>
        <h2 className="text-section-heading text-text-primary">{title}</h2>
        {subtitle && <p className="mt-xs text-body text-text-muted">{subtitle}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-sm">{actions}</div>}
    </div>
  );
}
