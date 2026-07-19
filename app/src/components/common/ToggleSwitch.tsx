import { forwardRef, type InputHTMLAttributes, type ReactNode } from "react";
import { cn } from "@/utils/cn";

interface ToggleSwitchProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "type"> {
  label: ReactNode;
}

/** Binary configuration — updates immediately, no confirmation required (03.md §22, 02.md §82). */
export const ToggleSwitch = forwardRef<HTMLInputElement, ToggleSwitchProps>(function ToggleSwitch(
  { label, className, id, ...rest },
  ref,
) {
  return (
    <label className={cn("inline-flex items-center gap-sm text-body text-text-primary", className)} htmlFor={id}>
      <span className="relative inline-flex h-5 w-9 shrink-0 items-center">
        <input
          ref={ref}
          type="checkbox"
          role="switch"
          id={id}
          className="peer absolute inset-0 z-10 h-5 w-9 cursor-pointer opacity-0"
          {...rest}
        />
        <span className="pointer-events-none absolute inset-0 rounded-full bg-border-muted transition-colors peer-checked:bg-accent peer-focus-visible:ring-2 peer-focus-visible:ring-accent peer-focus-visible:ring-offset-1" />
        <span className="pointer-events-none absolute left-[2px] h-4 w-4 rounded-full bg-surface shadow-card transition-transform peer-checked:translate-x-4" />
      </span>
      {label}
    </label>
  );
});
