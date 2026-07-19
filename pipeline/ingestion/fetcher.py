# pipeline/ingestion/fetcher.py
"""Fetch articles from NewsAPI (primary) → GNews (secondary) → RSS (last resort).

Cascade strategy:
  1. NewsAPI /v2/everything  — queried first; honors query params; free tier 100 req/day
     On 429: mark NewsAPI exhausted, all remaining queries skip to GNews
  2. GNews /v4/search         — queried only after NewsAPI is exhausted
     On 429: mark GNews exhausted, all remaining queries skip to RSS
  3. RSS feeds (FMCG trade press) — always available as final fallback

Rate limits:
  - NewsAPI: 1 request/second globally (semaphore + sleep)
  - GNews  : 100 requests/day on free tier; no per-second limit enforced here
  - RSS    : no rate limit; 1 retry on failure
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import feedparser
import requests
from requests import HTTPError

from pipeline.utils.config import PipelineConfig
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)


# ── Raw response containers ────────────────────────────────────────────────────


@dataclass
class FetchedArticle:
    """Minimal article representation before normalization."""

    title: str
    url: str
    source_name: str
    published_at: str  # raw string from API / feed (may be empty)
    description: str
    fetched_at: str  # ISO-8601 timestamp of fetch


# ── RSS feed registry ──────────────────────────────────────────────────────────

# FMCG / trade-press RSS feeds.
# Confirmed accessible in live testing:
#   - Livemint: 25-33 articles per query
#   - Just Food: 5-10 articles per query
#   - Food Business News (M&A): purpose-built M&A-only feed, highest signal
#   - Food Business News (PE): PE/investment deals in food & bev
#   - FoodNavigator: Europe-focused food & bev trade press
# ── RSS feed registry ──────────────────────────────────────────────────────────
#
# Confirmed accessible in live testing (Jul 17, 2026):
#   Working: Livemint, Just Food, FoodNavigator, FBN M&A/PE/Beverage/Latest,
#             ET Industry RSS, ET Manufacturing FMCG/Food Beverages/Recent.
# 403/404 — DO NOT ADD:
#   ET Retail sub-feeds (retail.economictimes.indiatimes.com/*): all 403.
#   Economic Times main (economictimes.indiatimes.com/news/*): 403.
#   Business Standard, Food Dive, Unilever press releases, Nestlé media,
#   CNBC TV18, The Hindu Business Line: were previously removed.
RSS_FEEDS: list[dict[str, str]] = [
    # ── India financial / business press ───────────────────────────────────
    {
        "name": "Livemint",
        "url": "https://www.livemint.com/rss/news",
    },
    {
        "name": "ET Industry RSS",
        "url": "https://economictimes.indiatimes.com/rssfeeds/13352306.cms",
    },
    {
        "name": "ET Manufacturing FMCG",
        "url": "https://manufacturing.economictimes.indiatimes.com/rss/fmcg",
    },
    {
        "name": "ET Manufacturing Food Beverages",
        "url": "https://manufacturing.economictimes.indiatimes.com/rss/food-beverages",
    },
    {
        "name": "ET Manufacturing Recent",
        "url": "https://manufacturing.economictimes.indiatimes.com/rss/recentstories",
    },
    # ── Global FMCG trade press ──────────────────────────────────────────
    {
        "name": "Just Food",
        "url": "https://www.just-food.com/feed/",
    },
    {
        "name": "Food Business News M&A",
        "url": "https://www.foodbusinessnews.net/rss/topic/133-mergers-and-acquisitions",
    },
    {
        "name": "Food Business News PE",
        "url": "https://www.foodbusinessnews.net/rss/topic/563-private-equity",
    },
    {
        "name": "FoodNavigator",
        "url": "https://www.foodnavigator.com/arc/outboundfeeds/rss",
    },
    {
        "name": "Food Business News Beverage",
        "url": "https://www.foodbusinessnews.net/rss/topic/414-beverage",
    },
    {
        "name": "Food Business News Latest",
        "url": "https://www.foodbusinessnews.net/rss/topic/413-latest-news",
    },
]


# ── NewsAPI client ─────────────────────────────────────────────────────────────


@dataclass
class _NewsAPIState:
    """Mutable state for rate-limiting across calls."""

    _semaphore_count: int = 1
    _last_request_time: float = 0.0

    def wait_for_slot(self) -> None:
        """Block until at least 1 second has passed since the last call."""
        import time

        elapsed = time.time() - self._last_request_time
        if elapsed < 1.0:
            time.sleep(1.0 - elapsed)
        self._last_request_time = time.time()


_newsapi_state = _NewsAPIState()


@dataclass
class NewsAPIFetcher:
    """Fetch articles from NewsAPI /v2/everything."""

    config: PipelineConfig = field(default_factory=PipelineConfig)
    _session: requests.Session = field(default_factory=requests.Session)

    BASE_URL: str = "https://newsapi.org/v2/everything"
    PAGE_SIZE: int = 20
    MAX_PAGES: int = 5
    TIMEOUT: int = 15
    MAX_RETRIES: int = 3

    def fetch(self, query: str, days_back: int) -> list[FetchedArticle] | None:
        """Fetch all pages for a single query.

        Returns None if NewsAPI is permanently exhausted (429 after all retries),
        indicating the daily rate limit has been hit. Callers should switch
        providers permanently for the remainder of the run.
        """
        articles: list[FetchedArticle] = []
        to_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        from_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime(
            "%Y-%m-%d"
        )

        for page in range(1, self.MAX_PAGES + 1):
            _newsapi_state.wait_for_slot()

            params = {
                "q": query,
                "from": from_date,
                "to": to_date,
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": self.PAGE_SIZE,
                "page": page,
                "apiKey": self.config.news_api_key,
            }

            raw = self._get(params)
            if raw is None:
                # None signals permanent exhaustion — do not fall back to RSS for
                # this query; mark NewsAPI as exhausted for all remaining queries.
                return None

            items = raw.get("articles", [])
            if not items:
                break

            for item in items:
                article = self._parse_article(item)
                if article is not None:
                    articles.append(article)

            total_results = raw.get("totalResults", 0)
            if page * self.PAGE_SIZE >= total_results:
                break

        return articles

    def _get(self, params: dict[str, Any]) -> dict[str, Any] | None:
        """GET with retry / backoff. Returns None on permanent failure."""
        for attempt in range(self.MAX_RETRIES):
            try:
                resp = self._session.get(
                    self.BASE_URL, params=params, timeout=self.TIMEOUT
                )
                if resp.status_code == 429:
                    wait_seconds = 2**attempt * 10
                    logger.warning(
                        f"NewsAPI rate limit (429), retrying in {wait_seconds}s "
                        f"(attempt {attempt + 1}/{self.MAX_RETRIES})"
                    )
                    time.sleep(wait_seconds)
                    continue
                resp.raise_for_status()
                return resp.json()
            except HTTPError as exc:
                # 5xx server errors — retry
                if 500 <= resp.status_code < 600:
                    wait_seconds = 2**attempt * 2
                    logger.warning(
                        f"NewsAPI {resp.status_code}, retrying in {wait_seconds}s "
                        f"(attempt {attempt + 1}/{self.MAX_RETRIES})"
                    )
                    time.sleep(wait_seconds)
                    continue
                logger.error(f"NewsAPI HTTP error {resp.status_code}: {exc}")
                return None
            except requests.RequestException as exc:
                logger.warning(
                    f"NewsAPI request failed: {exc}, "
                    f"retry {attempt + 1}/{self.MAX_RETRIES}"
                )
                time.sleep(2**attempt * 2)
                continue
        logger.error(
            f"NewsAPI failed after {self.MAX_RETRIES} attempts for query: {params.get('q')}"
        )
        return None

    @staticmethod
    def _parse_article(item: dict[str, Any]) -> FetchedArticle | None:
        title = (item.get("title") or "").strip()
        url = (item.get("url") or "").strip()
        if not title or not url or title == "[Removed]":
            return None
        return FetchedArticle(
            title=title,
            url=url,
            source_name=(item.get("source", {}) or {}).get("name", ""),
            published_at=(item.get("publishedAt") or "").strip(),
            description=(item.get("description") or "").strip(),
            fetched_at=datetime.now(timezone.utc).isoformat(),
        )


# ── GNews client ───────────────────────────────────────────────────────────────


@dataclass
class GNewsFetcher:
    """Fetch articles from GNews.io /v4/search.

    Used as secondary provider when NewsAPI is rate-limited (429).
    GNews free tier: 100 requests/day, max 10 results per page.
    """

    config: PipelineConfig = field(default_factory=PipelineConfig)
    _session: requests.Session = field(default_factory=requests.Session)

    BASE_URL: str = "https://gnews.io/api/v4/search"
    PAGE_SIZE: int = 10
    MAX_PAGES: int = 10  # 10 pages × 10 results = up to 100 results per query
    TIMEOUT: int = 15
    MAX_RETRIES: int = 3

    def fetch(self, query: str, days_back: int) -> list[FetchedArticle]:
        """Fetch all pages for a single query, returning all articles."""
        articles: list[FetchedArticle] = []

        to_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        from_date = (
            datetime.now(timezone.utc) - timedelta(days=days_back)
        ).strftime("%Y-%m-%d")

        for page in range(1, self.MAX_PAGES + 1):
            params = {
                "q": query,
                "from": from_date,
                "to": to_date,
                "lang": "en",
                "max": self.PAGE_SIZE,
                "page": page,
                "token": self.config.gnews_api_key,
            }

            raw = self._get(params)
            if raw is None:
                break

            items = raw.get("articles", [])
            if not items:
                break

            for item in items:
                article = self._parse_article(item)
                if article is not None:
                    articles.append(article)

            total_count = raw.get("totalArticles", 0)
            if page * self.PAGE_SIZE >= total_count:
                break

        return articles

    def _get(self, params: dict[str, Any]) -> dict[str, Any] | None:
        """GET with retry / backoff. Returns None on permanent failure."""
        for attempt in range(self.MAX_RETRIES):
            try:
                resp = self._session.get(
                    self.BASE_URL, params=params, timeout=self.TIMEOUT
                )
                if resp.status_code == 429:
                    wait_seconds = 2**attempt * 10
                    logger.warning(
                        f"GNews rate limit (429), retrying in {wait_seconds}s "
                        f"(attempt {attempt + 1}/{self.MAX_RETRIES})"
                    )
                    time.sleep(wait_seconds)
                    continue
                resp.raise_for_status()
                return resp.json()
            except HTTPError as exc:
                if 500 <= resp.status_code < 600:
                    wait_seconds = 2**attempt * 2
                    logger.warning(
                        f"GNews {resp.status_code}, retrying in {wait_seconds}s "
                        f"(attempt {attempt + 1}/{self.MAX_RETRIES})"
                    )
                    time.sleep(wait_seconds)
                    continue
                logger.error(f"GNews HTTP error {resp.status_code}: {exc}")
                return None
            except requests.RequestException as exc:
                logger.warning(
                    f"GNews request failed: {exc}, "
                    f"retry {attempt + 1}/{self.MAX_RETRIES}"
                )
                time.sleep(2**attempt * 2)
                continue
        logger.error(
            f"GNews failed after {self.MAX_RETRIES} attempts for query: {params.get('q')}"
        )
        return None

    @staticmethod
    def _parse_article(item: dict[str, Any]) -> FetchedArticle | None:
        title = (item.get("title") or "").strip()
        url = (item.get("url") or "").strip()
        if not title or not url:
            return None
        published_raw = (item.get("publishedAt") or "").strip()
        return FetchedArticle(
            title=title,
            url=url,
            source_name=(item.get("source", {}) or {}).get("name", ""),
            published_at=published_raw,
            description=(item.get("description") or "").strip(),
            fetched_at=datetime.now(timezone.utc).isoformat(),
        )


# ── RSS fetcher ────────────────────────────────────────────────────────────────


@dataclass
class RSSFetcher:
    """Fetch and parse RSS/Atom feeds."""

    _session: requests.Session = field(default_factory=requests.Session)
    TIMEOUT: int = 15
    MAX_RETRIES: int = 1

    def fetch_feed(
        self, url: str, feed_name: str, filter_keywords: list[str]
    ) -> list[FetchedArticle]:
        """Parse an RSS feed and return articles whose title/description
        contain at least one of the filter_keywords."""
        articles: list[FetchedArticle] = []

        for _ in range(self.MAX_RETRIES):
            try:
                resp = self._session.get(url, timeout=self.TIMEOUT)
                resp.raise_for_status()
                break
            except requests.RequestException as exc:
                logger.warning(f"RSS fetch failed for {url}: {exc}, retrying")
                time.sleep(2)
        else:
            logger.error(f"RSS fetch failed after {self.MAX_RETRIES} attempts: {url}")
            return []

        feed = feedparser.parse(resp.text)
        fetched_at = datetime.now(timezone.utc).isoformat()
        total_entries = len(feed.entries)

        for entry in feed.entries:
            title = (entry.get("title") or "").strip()
            link = (entry.get("link") or "").strip()
            if not title or not link:
                continue

            description = (entry.get("description") or "").strip()
            if not description:
                description = (entry.get("summary") or "").strip()

            # NOTE: RSS pre-filter removed. All entries from RSS feeds are passed
            # directly to Stage 4 (keyword_check), which applies the correct
            # deal-AND-(FMCG-or-company) regex logic with full visibility.
            # The old loose any-keyword substring pre-filter was dropping real
            # M&A deals (e.g. "Kroger acquiring Giant Eagle", "Ingredion to
            # acquire Tate & Lyle") that Stage 4 correctly handles.

            published = ""
            if hasattr(entry, "published") and entry.published:
                published = entry.published.strip()
            elif hasattr(entry, "updated") and entry.updated:
                published = entry.updated.strip()

            articles.append(
                FetchedArticle(
                    title=title,
                    url=link,
                    source_name=feed_name,
                    published_at=published,
                    description=description,
                    fetched_at=fetched_at,
                )
            )

        logger.info(
            f"[RSS_FUNNEL] feed={feed_name} | "
            f"total_entries={total_entries} | "
            f"after_prefilter={len(articles)}"
        )
        return articles

    def fetch_all_feeds(self, filter_keywords: list[str]) -> list[FetchedArticle]:
        """Fetch all registered RSS feeds."""
        all_articles: list[FetchedArticle] = []
        for feed_info in RSS_FEEDS:
            articles = self.fetch_feed(
                feed_info["url"], feed_info["name"], filter_keywords
            )
            logger.info(
                f"RSS feed '{feed_info['name']}': {len(articles)} articles fetched"
            )
            all_articles.extend(articles)
        return all_articles


# ── Combined ingestor ──────────────────────────────────────────────────────────


@dataclass
class ArticleFetcher:
    """High-level ingestion orchestrator: NewsAPI → GNews → RSS cascade.

    Provider priority:
      1. NewsAPI  — used first for all queries; honors query params
      2. GNews    — used only after NewsAPI is exhausted (429)
      3. RSS      — always available as last resort

    Once a provider returns 429, it is permanently marked exhausted and all
    remaining queries skip it. This prevents both APIs from being rate-limited
    simultaneously.
    """

    newsapi: NewsAPIFetcher = field(default_factory=NewsAPIFetcher)
    gnews: GNewsFetcher = field(default_factory=GNewsFetcher)
    rss: RSSFetcher = field(default_factory=RSSFetcher)

    # Provider exhaustion flags (set permanently once a 429 is hit)
    _newsapi_exhausted: bool = field(default=False, repr=False)
    _gnews_exhausted: bool = field(default=False, repr=False)

    def ingest(
        self,
        queries: list[str],
        days_back: int,
        rss_only: bool = False,
    ) -> list[FetchedArticle]:
        """
        Run all queries through the NewsAPI → GNews → RSS cascade.

        Args:
            queries: List of search query strings.
            days_back: Number of days to look back.
            rss_only: If True, skip both NewsAPI and GNews, use only RSS.
        """
        all_articles: dict[str, FetchedArticle] = {}  # keyed by URL dedup

        for query in queries:
            articles: list[FetchedArticle] = []

            if rss_only:
                rss_keywords = query.replace('"', "").split()
                rss_results = self.rss.fetch_all_feeds(rss_keywords)
                articles.extend(rss_results)

            elif self._newsapi_exhausted:
                # NewsAPI permanently exhausted — use GNews for all remaining queries
                if not self._gnews_exhausted:
                    logger.info(f"NewsAPI exhausted, querying GNews: {query!r}")
                    articles = self._fetch_gnews_or_rss(query, days_back)
                else:
                    # Both APIs exhausted — fall back to RSS
                    logger.info(
                        f"NewsAPI and GNews exhausted, querying RSS: {query!r}"
                    )
                    rss_keywords = query.replace('"', "").split()
                    articles = self.rss.fetch_all_feeds(rss_keywords)

            else:
                # Try NewsAPI first
                logger.info(f"Querying NewsAPI: {query!r}")
                newsapi_result = self.newsapi.fetch(query, days_back)

                if newsapi_result is None:
                    # NewsAPI permanently exhausted (429 after all retries)
                    self._newsapi_exhausted = True
                    logger.warning(
                        "NewsAPI is exhausted (rate limit hit). "
                        "Switching to GNews for remaining queries."
                    )
                    articles = self._fetch_gnews_or_rss(query, days_back)
                elif not newsapi_result:
                    # NewsAPI returned 0 articles for this query — try GNews
                    articles = self._fetch_gnews_or_rss(query, days_back)
                else:
                    articles = newsapi_result

            # Deduplicate by URL
            for article in articles:
                if article.url not in all_articles:
                    all_articles[article.url] = article

            logger.info(
                f"  -> {len(articles)} articles for {query!r} "
                f"(cumulative unique: {len(all_articles)})"
            )

        logger.info(
            f"Ingestion complete: {len(all_articles)} unique articles collected"
        )
        return list(all_articles.values())

    def _fetch_gnews_or_rss(
        self, query: str, days_back: int
    ) -> list[FetchedArticle]:
        """Try GNews; if permanently exhausted, fall back to RSS for all remaining queries."""
        if self._gnews_exhausted:
            rss_keywords = query.replace('"', "").split()
            return self.rss.fetch_all_feeds(rss_keywords)

        logger.info(f"Querying GNews: {query!r}")
        gnews_result = self.gnews.fetch(query, days_back)

        if gnews_result is None:
            # GNews permanently exhausted — switch to RSS for all remaining queries
            self._gnews_exhausted = True
            logger.warning(
                "GNews is exhausted. Switching to RSS for remaining queries."
            )
            rss_keywords = query.replace('"', "").split()
            return self.rss.fetch_all_feeds(rss_keywords)

        if not gnews_result:
            logger.info(
                f"GNews returned 0 articles for {query!r}, using RSS fallback"
            )
            rss_keywords = query.replace('"', "").split()
            return self.rss.fetch_all_feeds(rss_keywords)

        return gnews_result
