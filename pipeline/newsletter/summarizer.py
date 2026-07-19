# pipeline/newsletter/summarizer.py
"""LLM summarizer + deal value extraction for Phase 5.

Step 1 — Deal value extraction:
  Try regex patterns first (cheap). If nothing found, return "".
  Patterns: $Xbn, $Xm, ₹X crore, £Xm, etc.

Step 2 — LLM summary:
  For each scored deal (relevance_score == "pass"), call gpt-4o-mini
  to generate a 2-3 sentence summary: who, what, deal size, why it matters.
"""

from __future__ import annotations

import re

import openai

from pipeline.scoring import ScoredDeal
from pipeline.utils.config import PipelineConfig
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# ── Deal value regex patterns ──────────────────────────────────────────────────

_DEAL_VALUE_PATTERNS = [
    (r"\$\s*(\d+(?:\.\d+)?)\s*bn", "bn", "$"),  # $2.5bn
    (r"\$\s*(\d+(?:\.\d+)?)\s*m\b", "m", "$"),  # $500m
    (r"₹\s*(\d+(?:\.\d+)?)\s*crore", " crore", "₹"),  # ₹500 crore
    (r"£\s*(\d+(?:\.\d+)?)\s*m\b", "m", "£"),  # £200m
    (r"(\d+(?:\.\d+)?)\s*bn", "bn", "$"),  # 2.5bn
    (r"(\d+(?:\.\d+)?)\s*m\b", "m", "$"),  # 500m
    (r"(\d+(?:\.\d+)?)\s*million", "m", "$"),  # 500 million
]


def extract_deal_value(text: str) -> str:
    """
    Extract deal value from article title+snippet using regex.
    Returns a formatted string like "$500m" or "₹200 crore",
    or "" if no value found.
    """
    for pattern, unit, currency in _DEAL_VALUE_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            num = m.group(1)
            return f"{currency}{num}{unit}"
    return ""


# ── LLM summary prompt ─────────────────────────────────────────────────────────

_SUMMARY_PROMPT = """You are an FMCG deal analyst writing a short newsletter item.
Write 2-3 sentences summarizing the following deal.
Include: who the buyer/acquirer/investor is, who was acquired/invested in,
the deal type (acquisition, merger, stake purchase, funding round, investment),
any disclosed deal value, and why it matters for the FMCG sector.
If no deal value is mentioned, omit it from the summary.
Do not add your own opinions or external information.

Title: {title}
Snippet: {snippet}
Source: {source} ({domain})

Respond with exactly 2-3 sentences, no bullet points, no headings."""


class Summarizer:
    """Generate LLM summaries for scored deals."""

    def __init__(self, config: PipelineConfig, mock_llm: bool = False) -> None:
        self.config = config
        self.mock_llm = mock_llm
        self.client = None if mock_llm else openai.OpenAI(
            api_key=config.llm_api_key,
            base_url=config.llm_base_url,
        )
        self.model = config.llm_model

    def _mock_summary(self, deal: ScoredDeal, deal_value: str) -> str:
        """
        Deterministic stand-in for the real LLM summary — assembles a
        template sentence from fields already on the ScoredDeal, so
        --mock-llm still produces a plausible, non-empty summary for every
        deal without API cost or a real key.
        """
        value_clause = f" valued at {deal_value}" if deal_value else ""
        companies = ", ".join(deal.companies) if deal.companies else "an FMCG company"
        return (
            f"(Mock summary — no LLM call made.) {companies} is reported to be involved "
            f"in a {deal.deal_type or 'deal'}{value_clause}, per {deal.source}. "
            f"See the original article for full details."
        )

    def summarize_one(self, deal: ScoredDeal) -> ScoredDeal:
        """Generate and attach LLM summary to a single ScoredDeal."""
        # Extract deal value via regex (no LLM cost)
        deal_value = extract_deal_value(f"{deal.title} {deal.snippet}")

        if self.mock_llm:
            summary = self._mock_summary(deal, deal_value)
            return ScoredDeal(
                article_id=deal.article_id,
                title=deal.title,
                snippet=deal.snippet,
                url=deal.url,
                companies=deal.companies,
                deal_type=deal.deal_type,
                deal_value=deal_value,
                published_date=deal.published_date,
                source=deal.source,
                source_domain=deal.source_domain,
                credibility_tier=deal.credibility_tier,
                credibility_label=deal.credibility_label,
                relevance_score=deal.relevance_score,
                relevance_reason=deal.relevance_reason,
                summary=summary,
                fetched_at=deal.fetched_at,
                source_count=deal.source_count,
            )

        prompt = _SUMMARY_PROMPT.format(
            title=deal.title,
            snippet=deal.snippet or "(no description available)",
            source=deal.source,
            domain=deal.source_domain,
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=150,
            )
            summary = (response.choices[0].message.content or "").strip()
        except Exception as exc:
            logger.warning(f"Summary LLM call failed for {deal.article_id}: {exc}")
            summary = "(summary unavailable)"

        return ScoredDeal(
            article_id=deal.article_id,
            title=deal.title,
            snippet=deal.snippet,
            url=deal.url,
            companies=deal.companies,
            deal_type=deal.deal_type,
            deal_value=deal_value,
            published_date=deal.published_date,
            source=deal.source,
            source_domain=deal.source_domain,
            credibility_tier=deal.credibility_tier,
            credibility_label=deal.credibility_label,
            relevance_score=deal.relevance_score,
            relevance_reason=deal.relevance_reason,
            summary=summary,
            fetched_at=deal.fetched_at,
            source_count=deal.source_count,
        )


def summarize_deals(
    deals: list[ScoredDeal],
    config: PipelineConfig,
    mock_llm: bool = False,
) -> list[ScoredDeal]:
    """
    Generate LLM summaries for all scored deals with relevance_score == "pass".
    Returns a new list of ScoredDeal with summary and deal_value populated.
    Deals with relevance_score != "pass" are returned unchanged.
    """
    summarizer = Summarizer(config, mock_llm=mock_llm)
    summarized: list[ScoredDeal] = []
    pass_count = sum(1 for d in deals if d.relevance_score == "pass")

    logger.info(f"Summarizing {pass_count} deals ({'mock' if mock_llm else 'LLM'} calls)...")

    for deal in deals:
        if deal.relevance_score != "pass":
            summarized.append(deal)
            continue

        updated = summarizer.summarize_one(deal)
        summarized.append(updated)
        logger.debug(f"Summary for {deal.article_id}: {updated.summary[:60]}...")

    logger.info(f"Summaries generated for {len(summarized)} deals")
    return summarized
