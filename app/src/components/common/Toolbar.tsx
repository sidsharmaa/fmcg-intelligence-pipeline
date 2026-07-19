import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface ToolbarProps {
  children: ReactNode;
  className?: string;
}

/** Contains page actions ordered by importance (03.md §52). No floating toolbars (02.md §54). */
export function Toolbar({ children, className }: ToolbarProps) {
  return <div className={cn("flex flex-wrap items-center justify-between gap-sm", className)}>{children}</div>;
}
