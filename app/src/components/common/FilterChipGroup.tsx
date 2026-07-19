import { Chip } from "./Chip";
import { cn } from "@/utils/cn";

export interface ActiveFilter {
  id: string;
  label: string;
}

interface FilterChipGroupProps {
  filters: ActiveFilter[];
  onRemove: (id: string) => void;
  onClearAll?: () => void;
  className?: string;
}

/** Displays active filters as removable chips (03.md §51). */
export function FilterChipGroup({ filters, onRemove, onClearAll, className }: FilterChipGroupProps) {
  if (filters.length === 0) return null;

  return (
    <div className={cn("flex flex-wrap items-center gap-xs", className)}>
      {filters.map((filter) => (
        <Chip key={filter.id} label={filter.label} onRemove={() => onRemove(filter.id)} />
      ))}
      {onClearAll && filters.length > 1 && (
        <button
          type="button"
          onClick={onClearAll}
          className="text-caption text-text-muted underline-offset-2 hover:text-text-primary hover:underline"
        >
          Clear all
        </button>
      )}
    </div>
  );
}
