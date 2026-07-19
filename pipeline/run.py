# pipeline/run.py
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure the project root is on sys.path so absolute imports work
# regardless of whether we run as `python run.py` or `python -m pipeline.run`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.utils.config import PipelineConfig
from pipeline.utils.logger import get_logger

# Phase 2: Ingestion
from pipeline.ingestion.query_builder import build_queries
from pipeline.ingestion.fetcher import ArticleFetcher
from pipeline.ingestion.normalizer import ArticleNormalizer

# Phase 3: Cleaning
from pipeline.cleaning.merger import clean_articles, cleaned_to_dict_list

# Phase 4: Scoring
from pipeline.scoring.relevance import score_relevance
from collections import Counter
from pipeline.scoring.credibility import score_all, get_credibility_tier
from pipeline.scoring import ScoredDeal

# Phase 5: Newsletter
from pipeline.newsletter.summarizer import summarize_deals
from pipeline.newsletter.assembler import build_newsletter, newsletter_to_dict_list
from pipeline.newsletter.exporter import export_newsletter

logger = get_logger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="FMCG Deal Intelligence Newsletter Pipeline"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="Number of days to look back (default: from config)",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=None,
        help="Number of top deals for the newsletter (default: from config)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output directory (default: from config)",
    )
    parser.add_argument(
        "--skip-newsapi",
        action="store_true",
        default=False,
        help="Skip NewsAPI and use only RSS feeds (use when API key is exhausted or unavailable)",
    )
    parser.add_argument(
        "--mock-llm",
        action="store_true",
        default=False,
        help="Use mock LLM responses for relevance scoring (skip real API calls — for testing only)",
    )
    return parser.parse_args()


def _detect_deal_type(text: str, config: PipelineConfig) -> str:
    """Return the first matched deal-type keyword, or 'unknown'."""
    text_lower = text.lower()
    for kw in config.deal_keywords:
        if kw.lower() in text_lower:
            return kw
    return "unknown"


_STOPWORDS_TITLECASE = {
    "The", "A", "An", "In", "On", "At", "For", "To", "From", "With", "By",
    "Of", "And", "Or", "Is", "As", "Its", "New", "First",
}
# Deal-verb words that commonly appear title-cased at the start of a headline
# ("Vikas Khanna Invests in...") — stop a capitalized-phrase match here so the
# verb isn't swept into the extracted company name.
_DEAL_VERBS_TITLECASE = {
    "Acquires", "Acquire", "Acquired", "Acquiring", "Invests", "Invest",
    "Invested", "Investing", "Buys", "Buy", "Bought", "Buying", "Merges",
    "Merge", "Merged", "Merging", "Raises", "Raise", "Raised", "Raising",
    "Takes", "Take", "Took", "Taking", "Secures", "Secure", "Secured",
    "Securing", "Strengthens", "Strengthen", "Strengthened",
}
_CAPITALIZED_PHRASE_RE = __import__("re").compile(
    r"\b([A-Z][\w&.'-]*(?:\s+[A-Z][\w&.'-]*){0,3})\b"
)


def _detect_companies(text: str, config: PipelineConfig) -> list[str]:
    """
    Return FMCG company names found in text.

    Primary signal: match against the curated `fmcg_companies` seed list
    (high precision, known-good names). Fallback: extract capitalized
    proper-noun phrases (1-4 title-cased words) as a best-effort catch for
    acquirers/targets not on the seed list — the seed list can never be
    exhaustive, so this keeps deals from showing "Unknown" purely because a
    smaller/regional company isn't pre-listed. Fallback names are a weaker
    signal than the curated list and may occasionally include a non-company
    proper noun; this is a deliberate precision/recall trade-off favoring a
    populated "Companies" field over an empty one.
    """
    import re

    found: list[str] = []
    text_lower = text.lower()
    for company in config.fmcg_companies:
        if re.search(re.escape(company), text_lower, re.IGNORECASE):
            found.append(company)
    if found:
        return found

    for match in _CAPITALIZED_PHRASE_RE.finditer(text):
        words = match.group(1).strip().split()
        # Trim trailing words once a deal-verb is hit, so "Vikas Khanna
        # Invests" becomes "Vikas Khanna", not the full verb phrase.
        trimmed: list[str] = []
        for word in words:
            if word in _DEAL_VERBS_TITLECASE:
                break
            trimmed.append(word)
        if not trimmed or trimmed[0] in _STOPWORDS_TITLECASE:
            continue
        phrase = " ".join(trimmed)
        if len(phrase) < 3 or (phrase.isupper() and len(phrase) <= 4):
            # Skip short all-caps tokens like acronyms ("FMCG", "M&A") that
            # aren't reliably company names on their own.
            continue
        if phrase not in found:
            found.append(phrase)

    return found[:3]


def _build_scored_deals(
    cleaned_articles,
    relevance_passed,  # list[tuple[CleanedArticle, RelevanceResult]]
    config: PipelineConfig,
) -> list[ScoredDeal]:
    """Build ScoredDeal list from relevance-passed articles with credibility tiers."""
    scored_deals: list[ScoredDeal] = []
    fetched_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    # Credibility tier all relevance-passed articles at once
    credibility_results = score_all(
        [article for article, _ in relevance_passed], config
    )
    # Key by article_id since CleanedArticle is not hashable
    article_to_cred = {article.article_id: cred for article, cred in credibility_results}

    for article, rel_result in relevance_passed:
        text = f"{article.title} {article.snippet}"
        cred_result = article_to_cred[article.article_id]

        scored_deals.append(
            ScoredDeal(
                article_id=article.article_id,
                title=article.title,
                snippet=article.snippet or "",
                url=article.url,
                companies=_detect_companies(text, config),
                deal_type=_detect_deal_type(text, config),
                deal_value="",  # Phase 5: extract from LLM summary
                published_date=article.published_date or "",
                source=article.source,
                source_domain=article.source_domain,
                credibility_tier=cred_result.tier_score,
                credibility_label=cred_result.tier_label,
                relevance_score=rel_result.score,
                relevance_reason=rel_result.reason,
                summary="",  # Phase 5: LLM summary
                fetched_at=fetched_at,
                source_count=1 + len(article.related_sources),
            )
        )

    return scored_deals


_SCORED_DEAL_FIELDS = [
    "article_id",
    "title",
    "snippet",
    "url",
    "companies",
    "deal_type",
    "deal_value",
    "published_date",
    "source",
    "source_domain",
    "credibility_tier",
    "credibility_label",
    "relevance_score",
    "relevance_reason",
    "summary",
    "fetched_at",
    "source_count",
]


def _write_scored_deals(scored_deals: list[ScoredDeal], output_dir: Path) -> None:
    """Write scored deals to CSV and JSON files."""
    # JSON
    json_path = output_dir / "scored_deals.json"
    json_data = [
        {
            "article_id": d.article_id,
            "title": d.title,
            "snippet": d.snippet,
            "url": d.url,
            "companies": d.companies,
            "deal_type": d.deal_type,
            "deal_value": d.deal_value,
            "published_date": d.published_date,
            "source": d.source,
            "source_domain": d.source_domain,
            "credibility_tier": d.credibility_tier,
            "credibility_label": d.credibility_label,
            "relevance_score": d.relevance_score,
            "relevance_reason": d.relevance_reason,
            "summary": d.summary,
            "fetched_at": d.fetched_at,
            "source_count": d.source_count,
        }
        for d in scored_deals
    ]
    json_path.write_text(json.dumps(json_data, indent=2), encoding="utf-8")
    logger.info(f"Scored deals written to {json_path}")

    # CSV — always write (even if empty) so the file is always present
    csv_path = output_dir / "scored_deals.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=_SCORED_DEAL_FIELDS)
        writer.writeheader()
        if json_data:
            writer.writerows(json_data)
    logger.info(f"Scored deals written to {csv_path}")


def main() -> int:
    args = parse_args()
    config = PipelineConfig()

    # CLI overrides
    if args.days is not None:
        config.default_days = args.days
    if args.top_n is not None:
        config.default_top_n = args.top_n
    if args.output is not None:
        config.output_dir = args.output

    # Validate config
    errors = config.validate()
    if errors:
        for err in errors:
            logger.error(f"Config error: {err}")
        return 1

    logger.info("FMCG Deal Intelligence Pipeline started")
    logger.info(f"  Days: {config.default_days}")
    logger.info(f"  Top N: {config.default_top_n}")
    logger.info(f"  Output: {config.output_dir}")
    logger.info(f"  Mock LLM: {args.mock_llm}")

    # Ensure output dirs exist
    output_path = Path(config.output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    Path(config.newsletter_dir).mkdir(parents=True, exist_ok=True)

    # ── Phase 2: Ingestion ──────────────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info("PHASE 2: INGESTION")
    logger.info("=" * 60)

    # Build search queries from config keywords
    queries = build_queries(config)
    logger.info(f"Total queries to execute: {len(queries)}")

    # Fetch articles from NewsAPI + RSS fallback (or RSS-only if --rss-only)
    fetcher = ArticleFetcher()
    use_rss_only = args.skip_newsapi
    fetched_articles = fetcher.ingest(
        queries, config.default_days, rss_only=use_rss_only
    )
    logger.info(f"Total raw articles fetched: {len(fetched_articles)}")

    # Normalize to schema
    normalizer = ArticleNormalizer()
    raw_articles = normalizer.normalize_many(fetched_articles)
    logger.info(f"Normalized articles: {len(raw_articles)}")

    # Write raw_articles.json
    raw_path = output_path / "raw_articles.json"
    raw_path.write_text(
        json.dumps(normalizer.to_dict_list(raw_articles), indent=2), encoding="utf-8"
    )
    logger.info(f"Raw articles written to {raw_path}")

    logger.info("Phase 2 complete.")

    # ── Phase 3: Cleaning ──────────────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info("PHASE 3: CLEANING")
    logger.info("=" * 60)

    # Run cleaning: exact dedup -> near-duplicate clustering -> merge
    cleaned_articles = clean_articles(raw_articles, config)
    logger.info(f"Cleaned articles: {len(cleaned_articles)}")

    # ── Per-source funnel log ────────────────────────────────────────────────
    source_counter: "Counter" = Counter(a.source for a in cleaned_articles)
    logger.info("=" * 60)
    logger.info("PER-SOURCE FUNNEL (Phase 3 output)")
    logger.info("=" * 60)
    for src, count in source_counter.most_common():
        logger.info(f"  {src}: {count} articles")
    logger.info(f"  TOTAL: {len(cleaned_articles)}")

    # Write cleaned_articles.json
    cleaned_path = output_path / "cleaned_articles.json"
    cleaned_path.write_text(
        json.dumps(cleaned_to_dict_list(cleaned_articles), indent=2),
        encoding="utf-8",
    )
    logger.info(f"Cleaned articles written to {cleaned_path}")

    logger.info("Phase 3 complete.")

    # ── Phase 4: Scoring ───────────────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info("PHASE 4: SCORING")
    logger.info("=" * 60)

    # Relevance: keyword pre-filter + LLM check
    relevance_passed, step_a_passed = score_relevance(
        cleaned_articles, config, mock_llm=args.mock_llm
    )
    logger.info(f"Articles passing full relevance filter: {len(relevance_passed)}")

    # Build ScoredDeal objects with credibility tiers
    scored_deals = _build_scored_deals(cleaned_articles, relevance_passed, config)
    logger.info(f"Scored deals: {len(scored_deals)}")

    # Write output files
    _write_scored_deals(scored_deals, output_path)

    logger.info("Phase 4 complete.")

    # ── Phase 5: Newsletter Generation ───────────────────────────────────────
    logger.info("=" * 60)
    logger.info("PHASE 5: NEWSLETTER GENERATION")
    logger.info("=" * 60)

    # Summarize (LLM calls) for relevant deals
    summarized = summarize_deals(scored_deals, config, mock_llm=args.mock_llm)
    logger.info(f"Summarized deals: {len(summarized)}")

    # Build newsletter structure
    from datetime import timedelta

    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=config.default_days)
    newsletter = build_newsletter(
        summarized,
        period_start=str(start_date),
        period_end=str(end_date),
        top_n=config.default_top_n,
    )

    # Export to all formats
    paths = export_newsletter(newsletter, config.newsletter_dir)
    for fmt, path in paths.items():
        logger.info(f"  {fmt.upper()}: {path}")

    logger.info("Phase 5 complete.")
    logger.info("Pipeline finished successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
