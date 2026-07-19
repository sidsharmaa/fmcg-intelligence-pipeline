import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { Spinner } from "./Spinner";
import { cn } from "@/utils/cn";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md";

const VARIANT_STYLES: Record<ButtonVariant, string> = {
  primary: "bg-accent text-text-inverse hover:bg-accent-hover",
  secondary: "border border-border bg-surface text-text-primary hover:bg-border-muted",
  ghost: "text-text-primary hover:bg-border-muted",
  danger: "bg-danger text-text-inverse hover:opacity-90",
};

const SIZE_STYLES: Record<ButtonSize, string> = {
  sm: "h-8 px-sm text-body-sm",
  md: "h-9 px-md text-body",
};

interface ButtonProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  leftIcon?: LucideIcon;
  rightIcon?: LucideIcon;
  loading?: boolean;
  fullWidth?: boolean;
  children: ReactNode;
}

/** Triggers an action; never communicates information (02.md §40). Only one Primary button per viewport. */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  {
    variant = "primary",
    size = "md",
    leftIcon: LeftIcon,
    rightIcon: RightIcon,
    loading = false,
    fullWidth = false,
    disabled,
    className,
    children,
    type = "button",
    ...rest
  },
  ref,
) {
  const invertedSpinner = variant === "primary" || variant === "danger";

  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || loading}
      className={cn(
        "inline-flex items-center justify-center gap-xs whitespace-nowrap rounded-md font-medium transition-colors",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-surface",
        "disabled:cursor-not-allowed disabled:opacity-50",
        VARIANT_STYLES[variant],
        SIZE_STYLES[size],
        fullWidth && "w-full",
        className,
      )}
      {...rest}
    >
      {loading ? (
        <Spinner size={14} className={invertedSpinner ? "text-text-inverse" : undefined} />
      ) : (
        LeftIcon && <LeftIcon size={16} strokeWidth={2} aria-hidden="true" />
      )}
      <span>{children}</span>
      {!loading && RightIcon && <RightIcon size={16} strokeWidth={2} aria-hidden="true" />}
    </button>
  );
});
