import { cn } from "@/utils/cn";

interface SkeletonProps {
  className?: string;
}

/** Preserves layout during loading; should closely resemble the final content it replaces (03.md §27). */
export function Skeleton({ className }: SkeletonProps) {
  return <div className={cn("animate-pulse rounded-md bg-border-muted", className)} aria-hidden="true" />;
}
