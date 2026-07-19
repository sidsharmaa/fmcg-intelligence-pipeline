import { forwardRef, type AnchorHTMLAttributes, type ReactNode } from "react";
import { Link as RouterLink, type LinkProps as RouterLinkProps } from "react-router-dom";
import { ExternalLink as ExternalLinkIcon } from "lucide-react";
import { cn } from "@/utils/cn";

const LINK_STYLES = cn(
  "text-accent underline-offset-2 hover:underline",
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-1",
);

interface InternalLinkProps extends RouterLinkProps {
  children: ReactNode;
}

/** Internal navigation — uses React Router (03.md §29). */
export function Link({ className, children, ...rest }: InternalLinkProps) {
  return (
    <RouterLink className={cn(LINK_STYLES, className)} {...rest}>
      {children}
    </RouterLink>
  );
}

interface ExternalLinkProps extends AnchorHTMLAttributes<HTMLAnchorElement> {
  children: ReactNode;
}

/** Always opens in a new tab and visually indicates it (03.md §29, 07.md §10 "Open Source"). */
export const ExternalLink = forwardRef<HTMLAnchorElement, ExternalLinkProps>(function ExternalLink(
  { className, children, ...rest },
  ref,
) {
  return (
    <a ref={ref} target="_blank" rel="noopener noreferrer" className={cn(LINK_STYLES, "inline-flex items-center gap-xs", className)} {...rest}>
      {children}
      <ExternalLinkIcon size={12} aria-hidden="true" />
    </a>
  );
});
