import { Search, X } from "lucide-react";
import { cn } from "@/utils/cn";

interface SearchInputProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
  "aria-label"?: string;
}

/** Instant, debounced upstream by the caller, case-insensitive filtering (03.md §18, 07.md §14). */
export function SearchInput({ value, onChange, placeholder = "Search…", className, ...rest }: SearchInputProps) {
  return (
    <div className={cn("relative", className)}>
      <Search
        size={16}
        aria-hidden="true"
        className="pointer-events-none absolute left-sm top-1/2 -translate-y-1/2 text-text-muted"
      />
      <input
        type="text"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        aria-label={rest["aria-label"] ?? placeholder}
        className={cn(
          "h-9 w-full rounded-md border border-border bg-surface pl-8 pr-8 text-body text-text-primary placeholder:text-text-muted",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-1",
        )}
      />
      {value.length > 0 && (
        <button
          type="button"
          onClick={() => onChange("")}
          aria-label="Clear search"
          className={cn(
            "absolute right-sm top-1/2 -translate-y-1/2 text-text-muted transition-colors hover:text-text-primary",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
          )}
        >
          <X size={14} aria-hidden="true" />
        </button>
      )}
    </div>
  );
}
