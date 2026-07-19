import { Loader2 } from "lucide-react";
import { cn } from "@/utils/cn";

interface SpinnerProps {
  size?: number;
  className?: string;
  label?: string;
}

/** Short operations only — never full-page loading or pipeline execution (02.md §64, 03.md §26). */
export function Spinner({ size = 16, className, label = "Loading" }: SpinnerProps) {
  return (
    <Loader2
      size={size}
      strokeWidth={2}
      className={cn("animate-spin text-text-muted", className)}
      role="status"
      aria-label={label}
    />
  );
}
