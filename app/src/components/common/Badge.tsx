import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

export type BadgeVariant = "neutral" | "success" | "warning" | "danger" | "info" | "ai";

const VARIANT_STYLES: Record<BadgeVariant, string> = {
  neutral: "bg-border-muted text-text-muted",
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
  danger: "bg-danger-soft text-danger",
  info: "bg-info-soft text-info",
  ai: "bg-ai-soft text-ai",
};

interface BadgeProps {
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
}

/** Displays metadata only — never an action (03.md §7). */
export function Badge({ variant = "neutral", children, className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-sm px-sm py-[2px] text-micro font-medium",
        VARIANT_STYLES[variant],
        className,
      )}
    >
      {children}
    </span>
  );
}
