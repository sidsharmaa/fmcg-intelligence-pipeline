import { forwardRef, type ButtonHTMLAttributes } from "react";
import type { LucideIcon } from "lucide-react";
import { Tooltip } from "./Tooltip";
import { cn } from "@/utils/cn";

type IconButtonVariant = "ghost" | "secondary" | "danger";

const VARIANT_STYLES: Record<IconButtonVariant, string> = {
  ghost: "text-text-muted hover:bg-border-muted hover:text-text-primary",
  secondary: "border border-border bg-surface text-text-primary hover:bg-border-muted",
  danger: "text-danger hover:bg-danger-soft",
};

interface IconButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> {
  icon: LucideIcon;
  /** Required — every icon-only button needs an accessible label + tooltip (03.md §6). */
  label: string;
  variant?: IconButtonVariant;
  size?: number;
}

export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  { icon: IconComponent, label, variant = "ghost", size = 16, className, disabled, type = "button", ...rest },
  ref,
) {
  return (
    <Tooltip content={label}>
      <button
        ref={ref}
        type={type}
        aria-label={label}
        disabled={disabled}
        className={cn(
          "inline-flex h-8 w-8 items-center justify-center rounded-md transition-colors",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
          "disabled:cursor-not-allowed disabled:opacity-50",
          VARIANT_STYLES[variant],
          className,
        )}
        {...rest}
      >
        <IconComponent size={size} strokeWidth={2} aria-hidden="true" />
      </button>
    </Tooltip>
  );
});
