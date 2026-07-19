import { useState } from "react";
import { Calendar, Copy, ChevronDown, ChevronUp } from "lucide-react";
import { Badge, type BadgeVariant } from "./Badge";
import { CompanyChipGroup } from "./CompanyChipGroup";
import { ExternalLink } from "./Link";
import { IconButton } from "./IconButton";
import type { Deal } from "@/types/deal";
import type { CredibilityLabel } from "@/types/api";
import { cn } from "@/utils/cn";
import { useNotificationStore } from "@/store/notificationStore";

const TIER_VARIANT: Record<CredibilityLabel, BadgeVariant> = { tier1: "success", tier2: "info", tier3: "neutral" };
const TIER_LABEL: Record<CredibilityLabel, string> = {
  tier1: "High Credibility",
  tier2: "Medium Credibility",
  tier3: "Low Credibility",
};

interface DealCardProps {
  deal: Deal;
  className?: string;
}

/** Represents one shortlisted deal — the most important reusable component in the app (03.md §39). */
export function DealCard({ deal, className }: DealCardProps) {
  const [expanded, setExpanded] = useState(false);
  const push = useNotificationStore((state) => state.push);

  async function handleCopySummary() {
    try {
      await navigator.clipboard.writeText(deal.summary);
      push({ severity: "success", title: "Summary copied." });
    } catch {
      push({ severity: "error", title: "Copy failed.", description: "Clipboard access is unavailable." });
    }
  }

  return (
    <div className={cn("flex flex-col rounded-lg border border-border bg-surface p-md shadow-card", className)}>
      <div className="flex items-start justify-between gap-sm">
        <h3 className="text-card-heading text-text-primary">{deal.headline}</h3>
        <Badge variant={TIER_VARIANT[deal.credibilityLabel]}>{TIER_LABEL[deal.credibilityLabel]}</Badge>
      </div>

      <CompanyChipGroup companies={deal.companies} className="mt-sm" />

      <div className="mt-sm flex flex-wrap items-center gap-xs">
        <Badge variant="neutral">{deal.dealType}</Badge>
        {deal.dealValue && <Badge variant="ai">{deal.dealValue}</Badge>}
      </div>

      <p className="mt-sm line-clamp-3 text-body text-text-primary">{deal.summary}</p>

      <div className="mt-sm flex items-center gap-sm text-caption text-text-muted">
        <Calendar size={12} aria-hidden="true" />
        <span>{deal.publicationDate}</span>
        <span aria-hidden="true">·</span>
        <span className="truncate">{deal.publisher}</span>
      </div>

      <div className="mt-md flex items-center gap-sm border-t border-border pt-sm">
        <ExternalLink href={deal.originalUrl} className="text-body-sm">
          Open Source
        </ExternalLink>
        <button
          type="button"
          onClick={() => setExpanded((value) => !value)}
          aria-expanded={expanded}
          className={cn(
            "ml-auto inline-flex items-center gap-xs text-body-sm text-text-muted transition-colors hover:text-text-primary",
            "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-1",
          )}
        >
          {expanded ? "Hide details" : "View details"}
          {expanded ? <ChevronUp size={14} aria-hidden="true" /> : <ChevronDown size={14} aria-hidden="true" />}
        </button>
        <IconButton icon={Copy} label="Copy summary" onClick={handleCopySummary} />
      </div>

      {expanded && (
        <dl className="mt-sm grid grid-cols-2 gap-sm border-t border-border pt-sm text-body-sm">
          <div>
            <dt className="text-caption text-text-muted">Source domain</dt>
            <dd className="text-text-primary">{deal.sourceDomain}</dd>
          </div>
          <div>
            <dt className="text-caption text-text-muted">Extracted</dt>
            <dd className="text-text-primary">{deal.extractedAt}</dd>
          </div>
          <div className="col-span-2">
            <dt className="text-caption text-text-muted">Relevance reasoning</dt>
            <dd className="text-text-primary">{deal.relevanceReason}</dd>
          </div>
        </dl>
      )}
    </div>
  );
}
