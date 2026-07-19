import { AlertTriangle } from "lucide-react";
import { Button } from "./Button";
import { cn } from "@/utils/cn";

interface ErrorCardProps {
  title: string;
  description: string;
  onRetry?: () => void;
  technicalDetails?: string;
  className?: string;
}

/** Never exposes raw stack traces (02.md §65, 07.md §30). */
export function ErrorCard({ title, description, onRetry, technicalDetails, className }: ErrorCardProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center gap-sm rounded-lg border border-danger/30 bg-danger-soft p-xl text-center",
        className,
      )}
    >
      <AlertTriangle size={28} strokeWidth={1.5} aria-hidden="true" className="text-danger" />
      <p className="text-card-heading text-text-primary">{title}</p>
      <p className="max-w-sm text-body-sm text-text-muted">{description}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          Retry
        </Button>
      )}
      {technicalDetails && (
        <details className="mt-xs w-full max-w-sm text-left">
          <summary className="cursor-pointer text-caption text-text-muted">Technical details</summary>
          <pre className="mt-xs overflow-auto rounded-sm bg-surface p-sm font-mono text-micro text-text-muted">
            {technicalDetails}
          </pre>
        </details>
      )}
    </div>
  );
}
