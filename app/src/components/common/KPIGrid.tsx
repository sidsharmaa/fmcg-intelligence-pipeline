import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface KPIGridProps {
  children: ReactNode;
  className?: string;
}

/** Arranges up to 6 Metric Cards; responsive, equal height (03.md §61). */
export function KPIGrid({ children, className }: KPIGridProps) {
  return <div className={cn("grid grid-cols-2 gap-md sm:grid-cols-3 lg:grid-cols-6", className)}>{children}</div>;
}
