# pipeline/scoring/credibility.py
"""Credibility tiering: static domain-based source credibility scoring.

Tier 1 (high, score=3): major wire services and business press
Tier 2 (medium, score=2): established trade/business publications
Tier 3 / Unknown (score=1): all other domains
"""

from __future__ import annotations

from dataclasses import dataclass

from pipeline.cleaning.merger import CleanedArticle
from pipeline.utils.config import PipelineConfig
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# ── Tier scores ────────────────────────────────────────────────────────────────

TIER_LABELS = ("tier1", "tier2", "tier3")
TIER_SCORES = {"tier1": 3, "tier2": 2, "tier3": 1}


@dataclass
class CredibilityResult:
    """Credibility tiering result."""

    tier_label: str  # "tier1" | "tier2" | "tier3"
    tier_score: int  # 3 | 2 | 1


def get_credibility_tier(
    domain: str,
    config: PipelineConfig,
) -> CredibilityResult:
    """
    Assign a credibility tier to an article based on its source domain.

    Tier 1 (score=3): config.credibility_tier1_domains
    Tier 2 (score=2): config.credibility_tier2_domains
    Tier 3 / Unknown (score=1): all other domains
    """
    domain_lower = domain.lower()

    for d in config.credibility_tier1_domains:
        if d in domain_lower:
            return CredibilityResult(tier_label="tier1", tier_score=3)

    for d in config.credibility_tier2_domains:
        if d in domain_lower:
            return CredibilityResult(tier_label="tier2", tier_score=2)

    return CredibilityResult(tier_label="tier3", tier_score=1)


def score_all(
    articles: list[CleanedArticle],
    config: PipelineConfig,
) -> list[tuple[CleanedArticle, CredibilityResult]]:
    """
    Assign credibility tier to every article.
    Returns list of (article, CredibilityResult).
    """
    results: list[tuple[CleanedArticle, CredibilityResult]] = []
    tier_counts = {"tier1": 0, "tier2": 0, "tier3": 0}

    for article in articles:
        result = get_credibility_tier(article.source_domain, config)
        results.append((article, result))
        tier_counts[result.tier_label] += 1

    logger.info(
        f"Credibility tiers: {tier_counts['tier1']} Tier-1, "
        f"{tier_counts['tier2']} Tier-2, {tier_counts['tier3']} Tier-3 / Unknown"
    )
    return results
