import type { LucideIcon } from "lucide-react";
import { cn } from "@/utils/cn";

interface IconProps {
  icon: LucideIcon;
  size?: number;
  className?: string;
  /** Provide only when the icon conveys meaning on its own (no adjacent label). */
  label?: string;
}

export function Icon({ icon: IconComponent, size = 16, className, label }: IconProps) {
  return (
    <IconComponent
      size={size}
      strokeWidth={2}
      className={cn("shrink-0", className)}
      aria-hidden={label ? undefined : true}
      role={label ? "img" : undefined}
      aria-label={label}
    />
  );
}
