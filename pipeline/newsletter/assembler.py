# pipeline/newsletter/assembler.py
"""Build the newsletter structure from summarized deals.

Produces aNewsletterData` dataclass containing:
  - Header (period, deal count, published date)
  - List of `DealSection` (one per scored deal)
  - List of `WorthWatchingItem` (Tier-3 deals not in top-N)

Sorting order:
  1. Credibility tier (Tier 1 first, then Tier 2, then Tier 3)
  2. Recency (newest first within same tier)
  3. Deal type as tiebreaker (acquisition > merger > stake > funding > unknown)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pipeline.scoring import ScoredDeal
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# ── Deal type ordering ─────────────────────────────────────────────────────────

_DEAL_TYPE_ORDER = {
    "acquisition": 1,
    "merger": 2,
    "stake": 3,
    "funding round": 4,
    "invests in": 4,
    "raises $": 4,
    "unknown": 5,
}


def _deal_type_rank(deal_type: str) -> int:
    return _DEAL_TYPE_ORDER.get(deal_type.lower(), 5)


# ── Newsletter data structures ────────────────────────────────────────────────


@dataclass
class DealSection:
    """One deal section in the newsletter."""

    title: str
    companies: list[str]
    deal_type: str
    deal_value: str
    published_date: str
    source: str
    source_domain: str
    tier_label: str
    tier_score: int
    summary: str
    url: str
    companies_str: str  # human-readable: "Nestle + Unilever"
    source_count: int  # number of outlets reporting this story


@dataclass
class WorthWatchingItem:
    """A Tier-3, lower-tier, or single-source-unconfirmed deal to highlight separately."""

    title: str
    source: str
    source_domain: str
    tier_label: str
    url: str
    source_count: int = 1


@dataclass
class NewsletterData:
    """Complete newsletter data structure."""

    period_start: str  # YYYY-MM-DD
    period_end: str  # YYYY-MM-DD
    published_date: str  # human-readable
    total_deals: int
    tier1_count: int
    tier2_count: int
    tier3_count: int
    deal_sections: list[DealSection] = field(default_factory=list)
    worth_watching: list[WorthWatchingItem] = field(default_factory=list)
    is_empty: bool = False  # True when no qualifying deals were found


# ── Assembler ───────────────────────────────────────────────────────────────────


def _make_deal_section(deal: ScoredDeal) -> DealSection:
    """Convert a ScoredDeal into a DealSection."""
    companies_str = " + ".join(deal.companies) if deal.companies else "Unknown"
    return DealSection(
        title=deal.title,
        companies=deal.companies,
        companies_str=companies_str,
        deal_type=deal.deal_type,
        deal_value=deal.deal_value or "undisclosed",
        published_date=deal.published_date or "date not available",
        source=deal.source,
        source_domain=deal.source_domain,
        tier_label=deal.credibility_label,
        tier_score=deal.credibility_tier,
        summary=deal.summary or "(no summary available)",
        url=deal.url,
        source_count=deal.source_count,
    )


def _is_unconfirmed_low_tier(deal: ScoredDeal) -> bool:
    """
    Tier-3 sources are included but never used as the sole basis for a
    full deal write-up (PIPELINE.md credibility rule) — a Tier-3 deal
    reported by only one outlet is corroboration-free and is demoted to
    "Worth Watching" instead of the main newsletter body. A Tier-3 deal
    corroborated by multiple outlets (source_count > 1) is unaffected.
    """
    return deal.credibility_tier == 1 and deal.source_count <= 1


def _sort_key(deal: ScoredDeal) -> tuple[int, int, int]:
    """Sort key: tier_score desc, date desc (newest first), deal_type rank asc."""
    # Parse date: newer dates sort first → negate the date value
    date_tuple = (9999, 99, 99)  # default far-future
    if deal.published_date:
        try:
            parts = deal.published_date.split("-")
            y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
            date_tuple = (-y, -m, -d)
        except Exception:
            date_tuple = (0, 0, 0)

    # Tier score: higher is better → negate
    tier_neg = -deal.credibility_tier
    deal_rank = _deal_type_rank(deal.deal_type)

    return (tier_neg, date_tuple[0], deal_rank)


def build_newsletter(
    deals: list[ScoredDeal],
    period_start: str,
    period_end: str,
    top_n: int = 10,
) -> NewsletterData:
    """
    Assemble a NewsletterData from a list of ScoredDeal.

    - Only deals with relevance_score == "pass" are included.
    - Tier-3 deals reported by only one outlet are corroboration-free and
      never appear as a full write-up in the main body — they're demoted to
      "Worth Watching" regardless of top_n (credibility rule, PIPELINE.md).
    - Sorted by credibility tier (Tier 1 first), then recency (newest first).
    - Only the top-N remaining deals make the main body; the rest become
      "Worth Watching" too.
    """
    # Filter to relevant deals only
    relevant = [d for d in deals if d.relevance_score == "pass"]

    # Single-sourced Tier-3 deals never earn a full write-up, no matter how
    # they'd otherwise rank — they're corroboration-free.
    eligible = [d for d in relevant if not _is_unconfirmed_low_tier(d)]
    unconfirmed = [d for d in relevant if _is_unconfirmed_low_tier(d)]

    eligible_sorted = sorted(eligible, key=_sort_key)

    logger.info(
        f"[ASSEMBLER] {len(eligible_sorted)} eligible deals, "
        f"{len(unconfirmed)} flagged as single-source Tier-3 (top_n={top_n})"
    )
    for i, d in enumerate(eligible_sorted):
        logger.info(
            f"  [{i+1}] tier={d.credibility_label} | {d.published_date} | "
            f"{d.deal_type} | {d.title[:60]}"
        )

    # Slice into main body and worth-watching
    main_deals = eligible_sorted[:top_n]
    excluded_deals = eligible_sorted[top_n:]

    logger.info(
        f"[ASSEMBLER] {len(main_deals)} in main body, "
        f"{len(excluded_deals)} excluded (top_n={top_n})"
    )

    # Build deal sections
    deal_sections = [_make_deal_section(d) for d in main_deals]

    # Build worth-watching items: eligible-but-overflowed Tier 1/2 deals,
    # plus every single-source Tier-3 deal that was flagged out above.
    worth_watching = [
        WorthWatchingItem(
            title=d.title,
            source=d.source,
            source_domain=d.source_domain,
            tier_label=d.credibility_label,
            url=d.url,
            source_count=d.source_count,
        )
        for d in excluded_deals
        if d.credibility_tier <= 2  # include Tier-2 also in worth watching
    ] + [
        WorthWatchingItem(
            title=d.title,
            source=d.source,
            source_domain=d.source_domain,
            tier_label=d.credibility_label,
            url=d.url,
            source_count=d.source_count,
        )
        for d in unconfirmed
    ]

    tier_counts = {"tier1": 0, "tier2": 0, "tier3": 0}
    for d in relevant:
        tier_counts[d.credibility_label] += 1

    published = datetime.now().strftime("%B %d, %Y")

    newsletter = NewsletterData(
        period_start=period_start,
        period_end=period_end,
        published_date=published,
        total_deals=len(relevant),
        tier1_count=tier_counts["tier1"],
        tier2_count=tier_counts["tier2"],
        tier3_count=tier_counts["tier3"],
        deal_sections=deal_sections,
        worth_watching=worth_watching,
        is_empty=(len(deal_sections) == 0),
    )

    logger.info(
        f"Newsletter assembled: {len(deal_sections)} deals in main body, "
        f"{len(worth_watching)} worth-watching"
    )

    return newsletter


def newsletter_to_dict_list(newsletter: NewsletterData) -> list[dict[str, Any]]:
    """Serialize newsletter deal sections to a list of dicts (for CSV/JSON export)."""
    rows = []
    for i, deal in enumerate(newsletter.deal_sections):
        rows.append(
            {
                "rank": i + 1,
                "title": deal.title,
                "companies": deal.companies_str,
                "deal_type": deal.deal_type,
                "deal_value": deal.deal_value,
                "published_date": deal.published_date,
                "source": deal.source,
                "source_domain": deal.source_domain,
                "credibility_tier": deal.tier_score,
                "credibility_label": deal.tier_label,
                "summary": deal.summary,
                "url": deal.url,
                "source_count": deal.source_count,
            }
        )
    return rows
