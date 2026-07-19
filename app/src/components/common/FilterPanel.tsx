import type { ReactNode } from "react";
import { Button } from "./Button";
import { cn } from "@/utils/cn";

interface FilterPanelProps {
  /** Individual filter controls (Select/MultiSelect/Checkbox), composed by the consuming page. */
  children: ReactNode;
  onReset?: () => void;
  className?: string;
}

/** Reduces information; never initiates actions (02.md §59). Collapsible on mobile, persistent on desktop (03.md §50). */
export function FilterPanel({ children, onReset, className }: FilterPanelProps) {
  return (
    <div className={cn("flex flex-wrap items-end gap-sm", className)}>
      {children}
      {onReset && (
        <Button variant="ghost" size="sm" onClick={onReset}>
          Reset filters
        </Button>
      )}
    </div>
  );
}
