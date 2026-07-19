import { forwardRef, type InputHTMLAttributes, type ReactNode } from "react";
import { Check } from "lucide-react";
import { cn } from "@/utils/cn";

interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "type"> {
  label: ReactNode;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(function Checkbox(
  { label, className, id, ...rest },
  ref,
) {
  return (
    <label className={cn("inline-flex items-center gap-sm text-body text-text-primary", className)} htmlFor={id}>
      <span className="relative inline-flex h-4 w-4 shrink-0 items-center justify-center">
        <input ref={ref} type="checkbox" id={id} className="peer absolute inset-0 h-4 w-4 cursor-pointer opacity-0" {...rest} />
        <span
          className={cn(
            "pointer-events-none absolute inset-0 rounded-sm border border-border bg-surface transition-colors",
            "peer-checked:border-accent peer-checked:bg-accent",
            "peer-focus-visible:ring-2 peer-focus-visible:ring-accent peer-focus-visible:ring-offset-1",
          )}
        />
        <Check
          size={12}
          strokeWidth={3}
          aria-hidden="true"
          className="pointer-events-none relative hidden text-text-inverse peer-checked:block"
        />
      </span>
      {label}
    </label>
  );
});
