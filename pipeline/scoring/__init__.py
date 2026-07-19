# pipeline/scoring/__init__.py
"""Scoring stage — relevance filtering and credibility tiering.

Modules:
  - relevance : keyword pre-filter + LLM relevance check
  - credibility : static domain-based credibility tiering

Usage:
  >>> from pipeline.scoring.relevance import score_relevance
  >>> from pipeline.scoring.credibility import score_all
  >>> from pipeline.utils.config import PipelineConfig
  >>> config = PipelineConfig()
  >>> relevant = score_relevance(cleaned_articles, config)
  >>> scored = score_all([a for a, _ in relevant], config)
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ScoredDeal:
    """A cleaned article with relevance and credibility scores.

    Fields:
      article_id      : unique identifier from the cleaned article
      title           : article title
      url             : article URL
      companies       : FMCG company names detected in title+snippet
      deal_type       : deal-type keyword matched (e.g. "acquisition")
      deal_value      : deal value string (filled in Phase 5)
      published_date  : publication date string (YYYY-MM-DD or "")
      source          : news source name
      source_domain   : domain of the source
      credibility_tier: 3 (Tier-1), 2 (Tier-2), or 1 (Tier-3/Unknown)
      credibility_label: "tier1" | "tier2" | "tier3"
      relevance_score : "pass" | "fail"
      relevance_reason: LLM-provided reason for the relevance decision
      summary         : LLM-generated 2-3 sentence summary (Phase 5)
      fetched_at      : ISO timestamp when the article was fetched
      source_count    : number of distinct outlets reporting this story
                         (1 + len(related_sources) from cleaning); used to
                         gate Tier-3 single-source deals out of the
                         newsletter's main body (see newsletter/assembler.py)
    """

    article_id: str
    title: str
    snippet: str      # original article snippet (from CleanedArticle)
    url: str
    companies: list[str]
    deal_type: str
    deal_value: str
    published_date: str
    source: str
    source_domain: str
    credibility_tier: int
    credibility_label: str
    relevance_score: str
    relevance_reason: str
    summary: str
    fetched_at: str
    source_count: int = 1
