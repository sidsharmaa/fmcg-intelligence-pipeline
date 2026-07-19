import { cn } from "@/utils/cn";

export interface RadioOption {
  value: string;
  label: string;
}

interface RadioGroupProps {
  name: string;
  value: string;
  onChange: (value: string) => void;
  options: RadioOption[];
  className?: string;
}

/** Mutually exclusive selection (03.md §23). */
export function RadioGroup({ name, value, onChange, options, className }: RadioGroupProps) {
  return (
    <div role="radiogroup" className={cn("flex flex-col gap-sm", className)}>
      {options.map((option) => (
        <label key={option.value} className="inline-flex items-center gap-sm text-body text-text-primary">
          <span className="relative inline-flex h-4 w-4 shrink-0 items-center justify-center">
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="peer absolute inset-0 z-10 h-4 w-4 cursor-pointer opacity-0"
            />
            <span className="pointer-events-none absolute inset-0 rounded-full border border-border bg-surface transition-colors peer-checked:border-accent peer-focus-visible:ring-2 peer-focus-visible:ring-accent peer-focus-visible:ring-offset-1" />
            <span className="pointer-events-none hidden h-2 w-2 rounded-full bg-accent peer-checked:block" />
          </span>
          {option.label}
        </label>
      ))}
    </div>
  );
}
