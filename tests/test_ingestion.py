# tests/test_ingestion.py
"""Tests for the ingestion stage."""

from __future__ import annotations

from pipeline.ingestion.query_builder import build_queries
from pipeline.ingestion.fetcher import FetchedArticle
from pipeline.ingestion.normalizer import (
    ArticleNormalizer,
    RawArticle,
    _sha256_id,
    _extract_domain,
    _parse_published_date,
)


# ── Fixtures ───────────────────────────────────────────────────────────────────

def make_config() -> "PipelineConfig":
    from pipeline.utils.config import PipelineConfig
    cfg = PipelineConfig()
    cfg.deal_keywords = ["acquisition", "merger"]
    cfg.fmcg_keywords = ["FMCG", "beverage"]
    cfg.fmcg_companies = ["Nestle", "Unilever"]
    return cfg


# ── Query builder tests ────────────────────────────────────────────────────────

class TestQueryBuilder:
    def test_cross_product_queries(self) -> None:
        cfg = make_config()
        queries = build_queries(cfg)
        assert '"acquisition" AND "FMCG"' in queries
        assert '"merger" AND "beverage"' in queries

    def test_company_queries(self) -> None:
        cfg = make_config()
        queries = build_queries(cfg)
        assert any("Nestle" in q and "acquisition" in q for q in queries)
        assert any("Unilever" in q and "merger" in q for q in queries)

    def test_no_duplicate_queries(self) -> None:
        cfg = make_config()
        queries = build_queries(cfg)
        assert len(queries) == len(set(queries))


# ── Normalizer tests ───────────────────────────────────────────────────────────

class TestNormalizerHelpers:
    def test_sha256_id_deterministic(self) -> None:
        url = "https://reuters.com/article/123"
        assert _sha256_id(url) == _sha256_id(url)

    def test_sha256_id_different_urls(self) -> None:
        url1 = "https://reuters.com/article/123"
        url2 = "https://reuters.com/article/456"
        assert _sha256_id(url1) != _sha256_id(url2)

    def test_extract_domain_https(self) -> None:
        assert _extract_domain("https://www.reuters.com/article/123") == "reuters.com"
        assert _extract_domain("https://BBC.co.uk/news") == "bbc.co.uk"

    def test_extract_domain_http(self) -> None:
        assert _extract_domain("http://www.bloomberg.com/news") == "bloomberg.com"

    def test_parse_published_date_iso(self) -> None:
        assert _parse_published_date("2026-07-15T12:00:00Z") == "2026-07-15"
        assert _parse_published_date("2026-07-15T08:30:00+05:30") == "2026-07-15"

    def test_parse_published_date_rfc822(self) -> None:
        assert _parse_published_date("Mon, 15 Jul 2026 12:00:00 GMT") == "2026-07-15"

    def test_parse_published_date_empty(self) -> None:
        assert _parse_published_date("") == ""
        assert _parse_published_date("  ") == ""

    def test_parse_published_date_invalid(self) -> None:
        assert _parse_published_date("not a date") == ""


class TestArticleNormalizer:
    def normalize_one(self, **kwargs: str) -> FetchedArticle:
        defaults = {
            "title": "Test Article",
            "url": "https://example.com/article",
            "source_name": "TestSource",
            "published_at": "2026-07-15T10:00:00Z",
            "description": "Test description",
            "fetched_at": "2026-07-16T12:00:00Z",
        }
        defaults.update(kwargs)
        return FetchedArticle(**defaults)

    def test_valid_article_normalized(self) -> None:
        normalizer = ArticleNormalizer()
        article = self.normalize_one()
        result = normalizer.normalize_one(article)
        assert result is not None
        assert result.title == "Test Article"
        assert result.url == "https://example.com/article"
        assert result.source == "TestSource"
        assert result.source_domain == "example.com"
        assert result.published_date == "2026-07-15"
        assert result.snippet == "Test description"

    def test_missing_title_returns_none(self) -> None:
        normalizer = ArticleNormalizer()
        article = self.normalize_one(title="")
        assert normalizer.normalize_one(article) is None

    def test_missing_url_returns_none(self) -> None:
        normalizer = ArticleNormalizer()
        article = self.normalize_one(url="")
        assert normalizer.normalize_one(article) is None

    def test_removed_title_returns_none(self) -> None:
        normalizer = ArticleNormalizer()
        article = self.normalize_one(title="[Removed]")
        assert normalizer.normalize_one(article) is None

    def test_null_description_becomes_empty_string(self) -> None:
        normalizer = ArticleNormalizer()
        article = self.normalize_one(description="")
        result = normalizer.normalize_one(article)
        assert result is not None
        assert result.snippet == ""

    def test_strips_html_tags_from_snippet(self) -> None:
        normalizer = ArticleNormalizer()
        article = self.normalize_one(description="<p>Hello <b>World</b></p>")
        result = normalizer.normalize_one(article)
        assert result is not None
        assert "<" not in result.snippet
        assert "Hello" in result.snippet

    def test_normalize_many_drops_invalid(self) -> None:
        normalizer = ArticleNormalizer()
        articles = [
            self.normalize_one(title="Valid 1", url="https://example.com/1"),
            self.normalize_one(title="", url="https://example.com/2"),   # invalid
            self.normalize_one(title="Valid 2", url="https://example.com/3"),
        ]
        results = normalizer.normalize_many(articles)
        assert len(results) == 2
        assert all(r.title.startswith("Valid") for r in results)

    def test_normalize_many_sorts_by_date_desc(self) -> None:
        normalizer = ArticleNormalizer()
        articles = [
            self.normalize_one(title="Older", url="https://example.com/1",
                              published_at="2026-07-10T10:00:00Z"),
            self.normalize_one(title="Newer", url="https://example.com/2",
                              published_at="2026-07-15T10:00:00Z"),
            self.normalize_one(title="Middle", url="https://example.com/3",
                              published_at="2026-07-12T10:00:00Z"),
        ]
        results = normalizer.normalize_many(articles)
        titles = [r.title for r in results]
        assert titles == ["Newer", "Middle", "Older"]

    def test_to_dict_list_serializable(self) -> None:
        normalizer = ArticleNormalizer()
        articles = [self.normalize_one(title="Test", url="https://example.com/1")]
        dicts = normalizer.to_dict_list(normalizer.normalize_many(articles))
        assert isinstance(dicts, list)
        assert dicts[0]["title"] == "Test"
        assert dicts[0]["article_id"] is not None
        import json
        json.dumps(dicts)  # must not raise
