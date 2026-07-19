import { X } from "lucide-react";
import { cn } from "@/utils/cn";

interface ChipProps {
  label: string;
  onRemove?: () => void;
  disabled?: boolean;
  className?: string;
}

/** Represents a selected/active filter. Unlike Badge, a Chip is always removable (03.md §9). */
export function Chip({ label, onRemove, disabled, className }: ChipProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-xs rounded-full border border-border bg-surface px-sm py-[2px] text-body-sm text-text-primary",
        className,
      )}
    >
      {label}
      {onRemove && (
        <button
          type="button"
          onClick={onRemove}
          disabled={disabled}
          aria-label={`Remove ${label} filter`}
          className={cn(
            "rounded-full text-text-muted transition-colors hover:text-danger",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent",
          )}
        >
          <X size={12} aria-hidden="true" />
        </button>
      )}
    </span>
  );
}
