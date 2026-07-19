import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface AnalyticsGridProps {
  children: ReactNode;
  className?: string;
}

/** Arranges AnalyticsCards — one visualization per card, equal spacing (03.md §79, §42). */
export function AnalyticsGrid({ children, className }: AnalyticsGridProps) {
  return <div className={cn("grid gap-md md:grid-cols-2", className)}>{children}</div>;
}
