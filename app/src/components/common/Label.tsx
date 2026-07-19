import type { LabelHTMLAttributes, ReactNode } from "react";
import { cn } from "@/utils/cn";

interface LabelProps extends LabelHTMLAttributes<HTMLLabelElement> {
  children: ReactNode;
  required?: boolean;
}

/** Always visible — never replaced by placeholder text (03.md §13). */
export function Label({ children, required, className, ...rest }: LabelProps) {
  return (
    <label className={cn("mb-xs block text-body-sm font-medium text-text-primary", className)} {...rest}>
      {children}
      {required && (
        <span className="ml-[2px] text-danger" aria-hidden="true">
          *
        </span>
      )}
    </label>
  );
}
