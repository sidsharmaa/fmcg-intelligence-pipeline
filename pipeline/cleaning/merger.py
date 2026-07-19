# pipeline/cleaning/merger.py
"""Merge near-duplicate clusters into a single CleanedArticle.

For each cluster:
  1. Select the representative: earliest published_date, tiebreak by credibility.
  2. Build related_sources list from all merged articles.
  3. Return a CleanedArticle dataclass.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pipeline.cleaning.dedup import exact_dedup, find_near_duplicate_clusters
from pipeline.ingestion.normalizer import RawArticle
from pipeline.utils.config import PipelineConfig
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# ── Schema ────────────────────────────────────────────────────────────────────


@dataclass
class CleanedArticle:
    """A de-duplicated article with any merged duplicates tracked."""

    article_id: str
    title: str
    url: str
    source: str
    source_domain: str
    published_date: str
    snippet: str
    fetched_at: str
    related_sources: list[dict[str, Any]] = field(default_factory=list)


# ── Credibility scoring ────────────────────────────────────────────────────────

_TIER_SCORES: dict[str, int] = {
    "tier1": 3,
    "tier2": 2,
    "tier3": 1,
    "unknown": 1,
}


def _get_tier(article: RawArticle, config: PipelineConfig) -> str:
    domain = article.source_domain.lower()
    if any(d in domain for d in config.credibility_tier1_domains):
        return "tier1"
    if any(d in domain for d in config.credibility_tier2_domains):
        return "tier2"
    return "tier3"


def _tier_score(tier: str) -> int:
    return _TIER_SCORES.get(tier, 1)


# ── Representative selection ──────────────────────────────────────────────────


def _select_representative(
    cluster: list[int],
    articles: list[RawArticle],
    config: PipelineConfig,
) -> int:
    """
    Pick the best representative from a cluster of article indices.

    Sort priority:
      1. Earliest published_date ("" treated as +infinity — goes last)
      2. Highest credibility tier score (Tier 1 > Tier 2 > Tier 3)
    """

    def sort_key(idx: int) -> tuple:
        article = articles[idx]
        tier = _get_tier(article, config)
        # Empty date = later (less desirable)
        date = article.published_date if article.published_date else "9999-99-99"
        return (date, -_tier_score(tier))

    cluster.sort(key=sort_key)
    return cluster[0]


# ── Merge ──────────────────────────────────────────────────────────────────────


def _article_to_dict(article: RawArticle) -> dict[str, Any]:
    return {
        "title": article.title,
        "url": article.url,
        "source": article.source,
        "source_domain": article.source_domain,
        "published_date": article.published_date,
        "snippet": article.snippet,
    }


def merge_cluster(
    representative_idx: int,
    cluster: list[int],
    articles: list[RawArticle],
    config: PipelineConfig,
) -> CleanedArticle:
    """Build a CleanedArticle from a cluster of RawArticle indices."""
    rep = articles[representative_idx]
    related: list[dict[str, Any]] = []

    for idx in cluster:
        if idx == representative_idx:
            continue
        merged = _article_to_dict(articles[idx])
        related.append(merged)
        logger.debug(
            f"  Merged [{articles[idx].source}] {articles[idx].title[:50]} "
            f"into {rep.source}: {rep.title[:50]}"
        )

    return CleanedArticle(
        article_id=rep.article_id,
        title=rep.title,
        url=rep.url,
        source=rep.source,
        source_domain=rep.source_domain,
        published_date=rep.published_date,
        snippet=rep.snippet,
        fetched_at=rep.fetched_at,
        related_sources=related,
    )


# ── Full pipeline ───────────────────────────────────────────────────────────────


def clean_articles(
    articles: list[RawArticle],
    config: PipelineConfig,
    similarity_threshold: float | None = None,
) -> list[CleanedArticle]:
    """
    Full cleaning pipeline:
      1. Exact dedup (URL + normalized title)
      2. Near-duplicate clustering (TF-IDF cosine similarity)
      3. Representative selection + merge

    Returns list of CleanedArticle sorted by published_date descending.
    """
    threshold = (
        similarity_threshold
        if similarity_threshold is not None
        else config.similarity_threshold
    )

    # Step 1: exact dedup
    unique_articles = exact_dedup(articles)
    if not unique_articles:
        logger.warning("No articles after exact dedup — returning empty list")
        return []

    # Step 2: near-duplicate clusters
    clusters = find_near_duplicate_clusters(unique_articles, threshold=threshold)

    # Step 3: merge each cluster
    cleaned: list[CleanedArticle] = []
    for cluster in clusters:
        rep_idx = _select_representative(cluster, unique_articles, config)
        cleaned_article = merge_cluster(rep_idx, cluster, unique_articles, config)
        cleaned.append(cleaned_article)

    # Sort by published_date descending, empty dates last
    def _sort_key(a: CleanedArticle) -> tuple[int, int | float, str]:
        date = a.published_date
        if not date:
            return (1, 0, "")  # group 1 = last, then 0, empty string
        # Negate date components for descending sort while keeping empty dates in group 1
        y, m, d = date.split("-")
        return (0, -(int(y) * 10000 + int(m) * 100 + int(d)), date)

    cleaned.sort(key=_sort_key)

    total_merged = sum(len(c.related_sources) for c in cleaned)
    logger.info(
        f"Cleaning complete: {len(cleaned)} cleaned articles "
        f"({total_merged} articles merged into related_sources)"
    )

    return cleaned


def cleaned_to_dict_list(
    articles: list[CleanedArticle],
) -> list[dict[str, Any]]:
    """Serialize a list of CleanedArticle to JSON-compatible dicts."""
    return [
        {
            "article_id": a.article_id,
            "title": a.title,
            "url": a.url,
            "source": a.source,
            "source_domain": a.source_domain,
            "published_date": a.published_date,
            "snippet": a.snippet,
            "fetched_at": a.fetched_at,
            "related_sources": a.related_sources,
        }
        for a in articles
    ]
