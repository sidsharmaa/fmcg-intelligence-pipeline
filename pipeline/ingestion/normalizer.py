# pipeline/ingestion/normalizer.py
"""Normalize raw fetched article data into the RawArticle schema.

Schema (RawArticle dataclass):
  - article_id      : str  — SHA-256 hash of the canonical URL
  - title           : str  — article headline (never empty)
  - url             : str  — canonical article URL (never empty)
  - source          : str  — e.g. "Reuters"
  - source_domain   : str  — domain extracted from URL, e.g. "reuters.com"
  - published_date  : str  — YYYY-MM-DD (never None; empty string if unavailable)
  - snippet         : str  — short description (never None; empty string if unavailable)
  - fetched_at      : str  — ISO-8601 timestamp when the article was fetched
"""

from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any

from dateutil.parser import parse as parse_date

from pipeline.ingestion.fetcher import FetchedArticle

# ── Schema ────────────────────────────────────────────────────────────────────


@dataclass
class RawArticle:
    """Normalized article record matching the pipeline schema."""

    article_id: str
    title: str
    url: str
    source: str
    source_domain: str
    published_date: str
    snippet: str
    fetched_at: str


# ── Normalizer ─────────────────────────────────────────────────────────────────

_RE_PRUNE_HTML = re.compile(r"<[^>]+>")
_RFC822_DATES = re.compile(r"^\w{3},?\s+\d{1,2}\s+\w{3}\s+\d{4}")


def _sha256_id(url: str) -> str:
    return hashlib.sha256(url.strip().encode()).hexdigest()[:16]


def _extract_domain(url: str) -> str:
    """Return the bare domain from a URL, stripping www. and scheme."""
    match = re.match(r"https?://(?:www\.)?([^/]+)", url.strip())
    if match:
        domain = match.group(1).lower()
        return domain.removeprefix("www.")
    return ""


def _parse_published_date(raw: str) -> str:
    """
    Parse a variety of date strings into YYYY-MM-DD.
    Returns "" (empty string) if parsing fails entirely.
    Never raises; never returns None.
    """
    if not raw:
        return ""

    raw = raw.strip()
    if not raw:
        return ""

    # RFC 822 (RSS feeds): "Mon, 15 Jul 2026 12:00:00 GMT"
    if _RFC822_DATES.match(raw):
        try:
            dt = parsedate_to_datetime(raw)
            return dt.strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            pass

    # ISO 8601
    try:
        dt = parse_date(raw)
        return dt.strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        pass

    return ""


def _strip_html(text: str) -> str:
    return html.unescape(_RE_PRUNE_HTML.sub(" ", text)).strip()


def _clean_text(text: str) -> str:
    return html.unescape(text).strip()


class ArticleNormalizer:
    """Transform FetchedArticle records into RawArticle records."""

    def normalize_one(self, article: FetchedArticle) -> RawArticle | None:
        """
        Convert a FetchedArticle to a RawArticle.
        Returns None if the article is invalid (no title or no URL).
        """
        title = _clean_text(article.title or "")
        url = (article.url or "").strip()
        if not title or not url:
            return None

        # Drop placeholder / removed titles that some APIs return
        if title.lower() in ("[removed]", "removed", "null"):
            return None

        return RawArticle(
            article_id=_sha256_id(url),
            title=title,
            url=url,
            source=(article.source_name or "").strip(),
            source_domain=_extract_domain(url),
            published_date=_parse_published_date(article.published_at),
            snippet=_strip_html(article.description or ""),
            fetched_at=article.fetched_at,
        )

    def normalize_many(self, articles: list[FetchedArticle]) -> list[RawArticle]:
        """Convert a list of FetchedArticles, dropping invalid records."""
        normalized: list[RawArticle] = []
        for article in articles:
            record = self.normalize_one(article)
            if record is not None:
                normalized.append(record)

        if normalized:
            # Sort by published_date descending, then by title ascending for ties
            normalized.sort(
                key=lambda r: (r.published_date, r.title),
                reverse=True,
            )

        return normalized

    def to_dict_list(self, articles: list[RawArticle]) -> list[dict[str, Any]]:
        """Serialize a list of RawArticles to a JSON-compatible list of dicts."""
        return [
            {
                "article_id": r.article_id,
                "title": r.title,
                "url": r.url,
                "source": r.source,
                "source_domain": r.source_domain,
                "published_date": r.published_date,
                "snippet": r.snippet,
                "fetched_at": r.fetched_at,
            }
            for r in articles
        ]
