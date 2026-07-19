import type { ReactNode } from "react";
import { cn } from "@/utils/cn";

interface HelperTextProps {
  children: ReactNode;
  className?: string;
}

export function HelperText({ children, className }: HelperTextProps) {
  return <p className={cn("mt-xs text-caption text-text-muted", className)}>{children}</p>;
}
