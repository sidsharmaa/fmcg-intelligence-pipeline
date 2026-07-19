import { SectionHeader, DealCard, LoadingCard, Link } from "@/components/common";
import type { Deal } from "@/types/deal";
import type { CredibilityLabel } from "@/types/api";

interface RecentDealsSectionProps {
  deals: Deal[];
  loading?: boolean;
}

const TIER_ORDER: Record<CredibilityLabel, number> = { tier1: 0, tier2: 1, tier3: 2 };

/** Dashboard Section 3 (04.md §12) — max 5, highest credibility first, accepted deals only. */
export function RecentDealsSection({ deals, loading }: RecentDealsSectionProps) {
  const topDeals = [...deals]
    .sort((a, b) => TIER_ORDER[a.credibilityLabel] - TIER_ORDER[b.credibilityLabel])
    .slice(0, 5);

  return (
    <section>
      <SectionHeader
        title="Recent Deals"
        subtitle="Highest-credibility shortlisted deals from the latest run."
        actions={<Link to="/deals">View all deals</Link>}
      />
      <div className="mt-md grid gap-md sm:grid-cols-2 lg:grid-cols-3">
        {loading ? (
          <>
            <LoadingCard lines={4} />
            <LoadingCard lines={4} />
            <LoadingCard lines={4} />
          </>
        ) : topDeals.length === 0 ? (
          <p className="text-body-sm text-text-muted">No deals were shortlisted in the latest run.</p>
        ) : (
          topDeals.map((deal) => <DealCard key={deal.id} deal={deal} />)
        )}
      </div>
    </section>
  );
}
