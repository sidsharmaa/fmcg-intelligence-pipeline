import { cn } from "@/utils/cn";

// Allowed values only (03.md §8) — never invent new status terminology.
export type StatusValue =
  | "Idle"
  | "Running"
  | "Completed"
  | "Pending"
  | "Queued"
  | "Failed"
  | "Cancelled"
  | "Processing";

const STATUS_STYLES: Record<StatusValue, string> = {
  Idle: "bg-border-muted text-text-muted",
  Pending: "bg-border-muted text-text-muted",
  Queued: "bg-border-muted text-text-muted",
  Running: "bg-info-soft text-info",
  Processing: "bg-info-soft text-info",
  Completed: "bg-success-soft text-success",
  Failed: "bg-danger-soft text-danger",
  Cancelled: "bg-warning-soft text-warning",
};

interface StatusBadgeProps {
  status: StatusValue;
  className?: string;
}

const ANIMATED: Partial<Record<StatusValue, boolean>> = {
  Running: true,
  Processing: true,
};

export function StatusBadge({ status, className }: StatusBadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-xs rounded-sm px-sm py-[2px] text-micro font-medium",
        STATUS_STYLES[status],
        className,
      )}
    >
      <span
        className={cn("h-1.5 w-1.5 rounded-full bg-current", ANIMATED[status] && "animate-pulse")}
        aria-hidden="true"
      />
      {status}
    </span>
  );
}
