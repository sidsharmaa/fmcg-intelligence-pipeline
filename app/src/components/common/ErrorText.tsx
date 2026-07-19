import { AlertCircle } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface ErrorTextProps {
  children: ReactNode;
  className?: string;
}

/** Specific, actionable, short (03.md §15) — e.g. "Number must be greater than zero," not "Invalid." */
export function ErrorText({ children, className }: ErrorTextProps) {
  return (
    <p role="alert" className={cn("mt-xs flex items-center gap-xs text-caption text-danger", className)}>
      <AlertCircle size={12} aria-hidden="true" className="shrink-0" />
      {children}
    </p>
  );
}
