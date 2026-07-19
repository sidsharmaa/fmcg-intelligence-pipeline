import { Skeleton } from "./Skeleton";
import { cn } from "@/utils/cn";

interface LoadingCardProps {
  label?: string;
  lines?: number;
  className?: string;
}

/** Reserves layout while loading (03.md §57). */
export function LoadingCard({ label, lines = 3, className }: LoadingCardProps) {
  return (
    <div className={cn("rounded-lg border border-border bg-surface p-md shadow-card", className)}>
      {label && <p className="mb-sm text-caption text-text-muted">{label}</p>}
      <div className="flex flex-col gap-sm">
        {Array.from({ length: lines }).map((_, index) => (
          <Skeleton key={index} className={cn("h-4", index === lines - 1 ? "w-1/2" : "w-full")} />
        ))}
      </div>
    </div>
  );
}
