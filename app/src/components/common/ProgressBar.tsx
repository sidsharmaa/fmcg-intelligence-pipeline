import { cn } from "@/utils/cn";

interface ProgressBarProps {
  /** 0-100. Omit for an indeterminate bar (03.md §25 — prefer determinate whenever possible). */
  value?: number;
  label?: string;
  className?: string;
}

export function ProgressBar({ value, label, className }: ProgressBarProps) {
  const determinate = typeof value === "number";
  const clamped = determinate ? Math.min(100, Math.max(0, value)) : undefined;

  return (
    <div
      role="progressbar"
      aria-valuenow={clamped}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label}
      className={cn("h-2 w-full overflow-hidden rounded-full bg-border-muted", className)}
    >
      <div
        className={cn(
          "h-full rounded-full bg-accent transition-[width]",
          !determinate && "w-1/3 animate-[progress-indeterminate_1.2s_ease-in-out_infinite]",
        )}
        style={determinate ? { width: `${clamped}%` } : undefined}
      />
    </div>
  );
}
