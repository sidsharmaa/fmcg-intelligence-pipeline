import { Inbox, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface EmptyStateCardProps {
  title: string;
  description: string;
  icon?: LucideIcon;
  action?: ReactNode;
  className?: string;
}

/** Explains why nothing exists and what to do next — never just "No Data" (02.md §63). */
export function EmptyStateCard({ title, description, icon: IconComponent = Inbox, action, className }: EmptyStateCardProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center gap-sm rounded-lg border border-dashed border-border bg-surface p-2xl text-center",
        className,
      )}
    >
      <IconComponent size={32} strokeWidth={1.5} aria-hidden="true" className="text-text-muted" />
      <p className="text-card-heading text-text-primary">{title}</p>
      <p className="max-w-sm text-body-sm text-text-muted">{description}</p>
      {action}
    </div>
  );
}
