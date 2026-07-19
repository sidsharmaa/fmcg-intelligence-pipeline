import { Mail } from "lucide-react";
import type { NewsletterMetadata } from "@/types/dashboard";
import { Badge, type BadgeVariant } from "@/components/common/Badge";
import { cn } from "@/utils/cn";

const STATUS_META: Record<NewsletterMetadata["generationStatus"], { label: string; variant: BadgeVariant }> = {
  available: { label: "Ready", variant: "success" },
  generating: { label: "Generating…", variant: "info" },
  missing: { label: "Not generated", variant: "warning" },
};

interface NewsletterPreviewCardProps {
  newsletter: NewsletterMetadata;
  className?: string;
}

/** Preview only — never editable (03.md §63). Downloads are handled by the separate DownloadPanel. */
export function NewsletterPreviewCard({ newsletter, className }: NewsletterPreviewCardProps) {
  const status = STATUS_META[newsletter.generationStatus];

  return (
    <div className={cn("flex items-start gap-sm rounded-lg border border-border bg-surface p-md shadow-card", className)}>
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-ai-soft text-ai">
        <Mail size={18} strokeWidth={2} aria-hidden="true" />
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center justify-between gap-sm">
          <p className="truncate text-card-heading text-text-primary">{newsletter.title}</p>
          <Badge variant={status.variant}>{status.label}</Badge>
        </div>
        <p className="mt-xs text-body-sm text-text-muted">
          {newsletter.dealCount} {newsletter.dealCount === 1 ? "deal" : "deals"}
          {newsletter.generationTime && ` · Generated ${newsletter.generationTime}`}
        </p>
      </div>
    </div>
  );
}
