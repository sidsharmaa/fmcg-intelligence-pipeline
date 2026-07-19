# pipeline/utils/config.py
from __future__ import annotations

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class PipelineConfig:
    """Central configuration for the pipeline, loaded from env + CLI overrides."""

    # API keys (required)
    news_api_key: str = field(default_factory=lambda: os.getenv("NEWS_API_KEY", ""))
    gnews_api_key: str = field(default_factory=lambda: os.getenv("GNEWS_API_KEY", ""))
    llm_api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", ""))
    llm_model: str = field(
        default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o-mini")
    )
    llm_base_url: str = field(
        default_factory=lambda: os.getenv(
            "LLM_API_BASE_URL", "https://api.openai.com/v1"
        )
    )

    # Time window
    default_days: int = field(
        default_factory=lambda: int(os.getenv("DEFAULT_DAYS", "7"))
    )

    # Scoring thresholds
    similarity_threshold: float = field(
        default_factory=lambda: float(os.getenv("SIMILARITY_THRESHOLD", "0.85"))
    )
    similarity_model: str = field(
        default_factory=lambda: os.getenv("SIMILARITY_MODEL", "tfidf")
    )

    # Output
    output_dir: str = field(default_factory=lambda: os.getenv("OUTPUT_DIR", "./data"))
    newsletter_dir: str = field(
        default_factory=lambda: os.getenv("NEWSLETTER_DIR", "./newsletter")
    )

    # Newsletter
    default_top_n: int = field(
        default_factory=lambda: int(os.getenv("DEFAULT_TOP_N", "10"))
    )

    # Logging
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    log_format: str = field(default_factory=lambda: os.getenv("LOG_FORMAT", "text"))

    # Deal-type keywords for ingestion
    deal_keywords: list[str] = field(
        default_factory=lambda: [
            "acquires",
            "acquisition",
            "merger",
            "stake",
            "invests in",
            "funding round",
            "raises $",
            "buys",
            "takeover",
            "deal",
        ]
    )

    # FMCG sector keywords
    fmcg_keywords: list[str] = field(
        default_factory=lambda: [
            "FMCG",
            "consumer goods",
            "packaged food",
            "beverage",
            "personal care",
            "household goods",
            "cosmetics",
            "dairy",
            "snack food",
            "soft drink",
            "skin care",
            "hair care",
        ]
    )

    # Known FMCG company names (seed list — extendable)
    fmcg_companies: list[str] = field(
        default_factory=lambda: [
            # Global majors
            "Nestle",
            "Unilever",
            "Procter & Gamble",
            "P&G",
            "Kimberly-Clark",
            "Johnson & Johnson",
            "J&J",
            "Colgate-Palmolive",
            "Reckitt",
            "PepsiCo",
            "Coca-Cola",
            "Mondelez",
            "Kraft Heinz",
            "General Mills",
            # Indian FMCG
            "Hindustan Unilever",
            "HUL",
            "ITC",
            "Godrej",
            "Marico",
            "Britannia",
            "Tata Consumer",
            "Dabur",
            "Emami",
            "PGH",
            "Cavinkare",
            # Indian challengers / growth-stage
            "Parle",
            "Amul",
            "Varun Beverages",
            "Patanjali",
            "Honasa",
            "Mamaearth",
            "Bikaji",
            "Haldiram",
            "Zydus Wellness",
            "DS Group",
            # Global FMCG (international players with India/EMEA deal activity)
            "Danone",
            "Kellanova",
            "Mars",
            "Ferrero",
            "AB InBev",
            "Diageo",
            "Henkel",
            "L'Oréal",
            "Haleon",
            # Food ingredients / adjacent
            "Post Holdings",
            "J.M. Smucker",
            "McCormick",
            "Church & Dwight",
            "Herbalife",
            # Mid-cap / regional acquirers and investors observed in real
            # deal coverage — added because the pipeline's own live output
            # showed these being missed by the seed list (companies field
            # rendering "Unknown" despite the acquirer being named in the
            # headline). List is deliberately extendable, not exhaustive.
            "Second Nature Brands",
            "FlavorSum",
            "S&S Flavors",
            "Beverage Flavors International",
            "Naturis Cosmetics",
            "Sharrp Ventures",
            "Koncentra",
            "Royal A-ware",
            "Land O'Lakes",
            "yfood",
        ]
    )

    # Credibility tier domains. Both lists were audited against the domains
    # this pipeline's own ingestion actually returns in real runs (see
    # data/raw_articles.json source_domain distribution) — every domain
    # below has been observed firing in live output, so the tiering isn't
    # purely theoretical. globenewswire.com, wwd.com, and outlookbusiness.com
    # were added after that audit surfaced real hits with no tier assigned.
    credibility_tier1_domains: list[str] = field(
        default_factory=lambda: [
            "reuters.com",
            "bloomberg.com",
            "ft.com",
            "wsj.com",
            "apnews.com",
            "prnewswire.com",
            "businesswire.com",
            "globenewswire.com",
            "marketscreener.com",
        ]
    )

    credibility_tier2_domains: list[str] = field(
        default_factory=lambda: [
            "economictimes.indiatimes.com",
            "fooddive.com",
            "business-standard.com",
            "thehindubusinessline.com",
            "livemint.com",
            "forbes.com",
            "cnbc.com",
            "businessinsider.com",
            "pitchbook.com",
            "outlookbusiness.com",
            "wwd.com",
            # FMCG trade press — previously unclassified, elevated from Tier 3
            "foodbusinessnews.net",
            "just-food.com",
            "foodnavigator.com",
            "foodnavigator-usa.com",
            "confectionerynews.com",
            "beveragedaily.com",
            "just-drinks.com",
            "nutraingredients.com",
        ]
    )

    def validate(self) -> list[str]:
        """Return list of validation errors, empty if all valid."""
        errors = []
        if not self.news_api_key or self.news_api_key == "your_newsapi_key_here":
            errors.append("NEWS_API_KEY is not set")
        if not self.gnews_api_key or self.gnews_api_key == "your_gnews_api_key_here":
            errors.append("GNEWS_API_KEY is not set (RSS-only fallback will be used if NewsAPI is exhausted)")
        if not self.llm_api_key or self.llm_api_key == "your_llm_api_key_here":
            errors.append("LLM_API_KEY is not set")
        if self.similarity_threshold < 0.0 or self.similarity_threshold > 1.0:
            errors.append("SIMILARITY_THRESHOLD must be between 0.0 and 1.0")
        if self.default_days < 1:
            errors.append("DEFAULT_DAYS must be at least 1")
        return errors
