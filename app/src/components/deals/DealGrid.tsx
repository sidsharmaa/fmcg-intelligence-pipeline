import { DealCard, EmptyStateCard, LoadingCard, Button } from "@/components/common";
import type { Deal } from "@/types/deal";
import { cn } from "@/utils/cn";

interface DealGridProps {
  deals: Deal[];
  loading?: boolean;
  onClearFilters?: () => void;
  className?: string;
}

/** Deal Intelligence Section 4 — 3-col desktop / 2-col tablet / 1-col mobile (04.md §43). */
export function DealGrid({ deals, loading, onClearFilters, className }: DealGridProps) {
  if (loading) {
    return (
      <div className={cn("grid gap-md sm:grid-cols-2 lg:grid-cols-3", className)}>
        <LoadingCard lines={5} />
        <LoadingCard lines={5} />
        <LoadingCard lines={5} />
      </div>
    );
  }

  if (deals.length === 0) {
    return (
      <EmptyStateCard
        title="No deals found"
        description="No deals match the current search and filters."
        action={onClearFilters && <Button size="sm" onClick={onClearFilters}>Clear filters</Button>}
        className={className}
      />
    );
  }

  return (
    <div className={cn("grid gap-md sm:grid-cols-2 lg:grid-cols-3", className)}>
      {deals.map((deal) => (
        <DealCard key={deal.id} deal={deal} />
      ))}
    </div>
  );
}
