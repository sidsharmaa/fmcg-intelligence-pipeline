import { ArrowUp, ArrowDown, Minus, type LucideIcon } from "lucide-react";
import { cn } from "@/utils/cn";

export type TrendDirection = "positive" | "neutral" | "negative";

interface TrendIndicatorProps {
  direction: TrendDirection;
  percent: number;
  comparisonLabel?: string;
  className?: string;
}

const STYLES: Record<TrendDirection, string> = {
  positive: "text-success",
  neutral: "text-text-muted",
  negative: "text-danger",
};

const ICONS: Record<TrendDirection, LucideIcon> = {
  positive: ArrowUp,
  neutral: Minus,
  negative: ArrowDown,
};

export function TrendIndicator({ direction, percent, comparisonLabel, className }: TrendIndicatorProps) {
  const TrendIcon = ICONS[direction];
  return (
    <span className={cn("inline-flex items-center gap-xs text-caption font-medium", STYLES[direction], className)}>
      <TrendIcon size={12} strokeWidth={2.5} aria-hidden="true" />
      {Math.abs(percent)}%
      {comparisonLabel && <span className="font-normal text-text-muted">{comparisonLabel}</span>}
    </span>
  );
}
