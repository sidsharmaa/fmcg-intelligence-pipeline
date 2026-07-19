# pipeline/ingestion/query_builder.py
"""Build search query strings from config keywords.

Strategy (lean for NewsAPI free tier — 100 req/day limit):
  - Only the top deal keywords × top FMCG keywords (quoted, AND)
  - A curated list of 5 major FMCG company names with deal keywords
  - Deduplicated so identical query strings appear only once.
"""

from __future__ import annotations

from pipeline.utils.config import PipelineConfig
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# Top-tier keywords — high signal for FMCG M&A / investment deals
_TOP_DEAL_KEYWORDS = ["acquisition", "merger", "funding round", "invests in", "stake"]
_TOP_FMCG_KEYWORDS = [
    "FMCG",
    "consumer goods",
    "beverage",
    "personal care",
    "packaged food",
]
# Curated major FMCG companies — most likely to have deal news in the free tier window
_TOP_COMPANIES = ["Nestle", "Unilever", "PepsiCo", "Hindustan Unilever", "Dabur"]


def build_queries(config: PipelineConfig) -> list[str]:
    """Return a deduplicated list of search query strings."""
    queries: list[str] = []

    # ── Cross-product: top deal keyword × top FMCG keyword ─────────────────
    for deal_kw in _TOP_DEAL_KEYWORDS:
        for fmcg_kw in _TOP_FMCG_KEYWORDS:
            queries.append(f'"{deal_kw}" AND "{fmcg_kw}"')

    # ── Company-name queries ───────────────────────────────────────────────
    deal_disjunction = " OR ".join(_TOP_DEAL_KEYWORDS[:3])  # top 3 for the disjunction
    for company in _TOP_COMPANIES:
        queries.append(f'"{company}" AND ({deal_disjunction})')

    # ── Deduplicate while preserving order (Python 3.7+) ───────────────────
    seen: set[str] = set()
    unique_queries: list[str] = []
    for q in queries:
        if q not in seen:
            seen.add(q)
            unique_queries.append(q)

    logger.info(
        f"Built {len(unique_queries)} unique queries "
        f"({len(queries) - len(unique_queries)} duplicates removed)"
    )
    return unique_queries
