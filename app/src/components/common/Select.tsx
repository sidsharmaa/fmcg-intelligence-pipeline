import { ChevronDown } from "lucide-react";
import { cn } from "@/utils/cn";

export interface SelectOption {
  value: string;
  label: string;
}

interface SelectProps {
  value: string;
  onChange: (value: string) => void;
  options: SelectOption[];
  placeholder?: string;
  className?: string;
  "aria-label"?: string;
}

/** Native <select> — keyboard accessible by default (03.md §19). */
export function Select({ value, onChange, options, placeholder, className, ...rest }: SelectProps) {
  return (
    <div className={cn("relative", className)}>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-label={rest["aria-label"]}
        className={cn(
          "h-9 w-full appearance-none rounded-md border border-border bg-surface pl-sm pr-8 text-body text-text-primary",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-1",
        )}
      >
        {placeholder && (
          <option value="" disabled={value !== ""}>
            {placeholder}
          </option>
        )}
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      <ChevronDown
        size={14}
        aria-hidden="true"
        className="pointer-events-none absolute right-sm top-1/2 -translate-y-1/2 text-text-muted"
      />
    </div>
  );
}
