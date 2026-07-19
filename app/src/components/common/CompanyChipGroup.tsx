import { cn } from "@/utils/cn";

interface CompanyChipGroupProps {
  companies: string[];
  className?: string;
}

/** Companies appear alphabetically; overflow handled gracefully (03.md §40). */
export function CompanyChipGroup({ companies, className }: CompanyChipGroupProps) {
  if (companies.length === 0) return null;
  const sorted = [...companies].sort((a, b) => a.localeCompare(b));

  return (
    <div className={cn("flex flex-wrap gap-xs", className)}>
      {sorted.map((company) => (
        <span
          key={company}
          className="rounded-sm bg-border-muted px-sm py-[2px] text-micro font-medium text-text-primary"
        >
          {company}
        </span>
      ))}
    </div>
  );
}
