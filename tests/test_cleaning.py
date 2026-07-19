# tests/test_cleaning.py
"""Tests for the cleaning stage (deduplication + merge)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.cleaning.dedup import exact_dedup, find_near_duplicate_clusters
from pipeline.cleaning.merger import (
    CleanedArticle,
    _select_representative,
    _tier_score,
    _get_tier,
    clean_articles,
    cleaned_to_dict_list,
)
from pipeline.ingestion.normalizer import RawArticle
from pipeline.utils.config import PipelineConfig


# ── Fixtures ───────────────────────────────────────────────────────────────────

def make_raw(
    *,
    idx: int,
    title: str = "Test Article",
    url: str | None = None,
    source: str = "BBC",
    domain: str = "bbc.com",
    date: str = "2026-07-15",
    snippet: str = "Test snippet",
) -> RawArticle:
    url = url or f"https://{domain}/article-{idx}"
    return RawArticle(
        article_id=f"id-{idx}",
        title=title,
        url=url,
        source=source,
        source_domain=domain,
        published_date=date,
        snippet=snippet,
        fetched_at="2026-07-16T00:00:00Z",
    )


def make_config() -> PipelineConfig:
    return PipelineConfig()


# ── exact_dedup tests ─────────────────────────────────────────────────────────

class TestExactDedup:
    def test_no_dedup_required(self) -> None:
        articles = [
            make_raw(idx=1, title="Unilever acquires Vita.hz"),
            make_raw(idx=2, title="PepsiCo funding round"),
        ]
        result = exact_dedup(articles)
        assert len(result) == 2

    def test_same_url_drops(self) -> None:
        a1 = make_raw(idx=1, url="https://bbc.com/same", title="Article A")
        a2 = make_raw(idx=2, url="https://bbc.com/same", title="Article B")
        result = exact_dedup([a1, a2])
        assert len(result) == 1
        assert result[0].article_id == "id-1"

    def test_same_normalized_title_drops(self) -> None:
        a1 = make_raw(idx=1, title="Hello, World! Acquire Deal", url="https://a.com/1")
        a2 = make_raw(idx=2, title="hello world acquire deal", url="https://b.com/2")  # same normalized
        result = exact_dedup([a1, a2])
        assert len(result) == 1
        assert result[0].article_id == "id-1"

    def test_different_titles_kept(self) -> None:
        a1 = make_raw(idx=1, title="Unilever buys startup", url="https://a.com/1")
        a2 = make_raw(idx=2, title="PepsiCo invests in AI firm", url="https://b.com/2")
        result = exact_dedup([a1, a2])
        assert len(result) == 2


# ── near-duplicate clustering tests ────────────────────────────────────────────

class TestNearDuplicateClusters:
    def test_no_duplicates_all_singletons(self) -> None:
        articles = [
            make_raw(idx=1, title="Unilever acquires Vita", snippet="Unilever announced acquisition"),
            make_raw(idx=2, title="PepsiCo funding round", snippet="PepsiCo raises capital"),
        ]
        clusters = find_near_duplicate_clusters(articles, threshold=0.85)
        assert len(clusters) == 2
        assert all(len(c) == 1 for c in clusters)

    def test_near_duplicates_clustered(self) -> None:
        """Two articles with very similar text should cluster at a lower threshold."""
        articles = [
            make_raw(idx=1, title="Unilever acquires Vita.hz for $2bn",
                    url="https://reuters.com/1",
                    snippet="Unilever said it acquired Vita.hz for $2bn"),
            make_raw(idx=2, title="Unilever acquires Vita.hz in $2bn deal",
                    url="https://bbc.com/2",
                    snippet="Unilever announced the acquisition of Vita.hz for $2bn"),
        ]
        # Use 0.5 threshold — these two have enough common tokens to cluster
        clusters = find_near_duplicate_clusters(articles, threshold=0.5)
        multi = [c for c in clusters if len(c) > 1]
        assert len(multi) == 1
        assert set(multi[0]) == {0, 1}

    def test_different_articles_not_clustered(self) -> None:
        articles = [
            make_raw(idx=1, title="Unilever acquires Vita.hz for $2bn", snippet="Deal announced"),
            make_raw(idx=2, title="Tesla opens new factory in Berlin", snippet="Tesla expansion in Europe"),
        ]
        clusters = find_near_duplicate_clusters(articles, threshold=0.85)
        assert len(clusters) == 2  # two singletons

    def test_threshold_respected(self) -> None:
        """With threshold=0.99 (very high), different articles stay separate."""
        articles = [
            make_raw(idx=1, title="Unilever acquires Vita.hz", snippet="Deal done"),
            make_raw(idx=2, title="Nestle buys new brand", snippet="Nestle acquisition"),
        ]
        clusters = find_near_duplicate_clusters(articles, threshold=0.99)
        # Should remain as 2 singletons (not similar enough)
        assert len(clusters) == 2


# ── merger helpers tests ────────────────────────────────────────────────────────

class TestTierScore:
    def test_tier_order(self) -> None:
        assert _tier_score("tier1") == 3
        assert _tier_score("tier2") == 2
        assert _tier_score("tier3") == 1
        assert _tier_score("unknown") == 1

    def test_get_tier_tier1(self) -> None:
        cfg = make_config()
        article = make_raw(idx=1, domain="reuters.com")
        assert _get_tier(article, cfg) == "tier1"

    def test_get_tier_tier2(self) -> None:
        cfg = make_config()
        article = make_raw(idx=2, domain="economictimes.indiatimes.com")
        assert _get_tier(article, cfg) == "tier2"

    def test_get_tier_tier3(self) -> None:
        cfg = make_config()
        article = make_raw(idx=3, domain="randomblog.com")
        assert _get_tier(article, cfg) == "tier3"


# ── clean_articles integration test ──────────────────────────────────────────

class TestCleanArticles:
    def test_identical_articles_merged(self) -> None:
        """Two articles with the same URL: exact dedup drops id-2, id-1 survives with empty related_sources."""
        cfg = make_config()
        articles = [
            make_raw(idx=1, url="https://bbc.com/deal", title="Deal Article"),
            make_raw(idx=2, url="https://bbc.com/deal", title="Same URL Story"),
        ]
        cleaned = clean_articles(articles, cfg)
        assert len(cleaned) == 1
        assert cleaned[0].article_id == "id-1"
        # id-2 was dropped by exact dedup, not merged, so related_sources is empty
        assert len(cleaned[0].related_sources) == 0

    def test_singleton_returns_empty_related_sources(self) -> None:
        cfg = make_config()
        articles = [make_raw(idx=1, title="Unique Story", url="https://a.com/1")]
        cleaned = clean_articles(articles, cfg)
        assert len(cleaned) == 1
        assert cleaned[0].related_sources == []

    def test_earliest_date_is_representative(self) -> None:
        """When two articles are near-duplicates, the earlier-dated one wins."""
        cfg = make_config()
        articles = [
            make_raw(idx=1, title="Same story variant A",
                    url="https://a.com/1", date="2026-07-14"),
            make_raw(idx=2, title="Same story variant B",
                    url="https://b.com/2", date="2026-07-15"),
        ]
        clusters = find_near_duplicate_clusters(articles, threshold=0.5)
        rep_idx = _select_representative(clusters[0], articles, cfg)
        assert rep_idx == 0  # 2026-07-14 is earlier

    def test_sorted_by_date_desc(self) -> None:
        cfg = make_config()
        articles = [
            make_raw(idx=1, date="2026-07-10", title="Story July 10", url="https://a.com/1"),
            make_raw(idx=2, date="2026-07-17", title="Story July 17", url="https://b.com/2"),
            make_raw(idx=3, date="2026-07-14", title="Story July 14", url="https://c.com/3"),
        ]
        cleaned = clean_articles(articles, cfg)
        dates = [a.published_date for a in cleaned]
        assert dates == ["2026-07-17", "2026-07-14", "2026-07-10"]

    def test_empty_date_goes_last(self) -> None:
        cfg = make_config()
        articles = [
            make_raw(idx=1, date="2026-07-15", title="Dated Story", url="https://a.com/1"),
            make_raw(idx=2, date="", title="Undated Story", url="https://b.com/2"),
        ]
        cleaned = clean_articles(articles, cfg)
        assert cleaned[0].article_id == "id-1"
        assert cleaned[1].article_id == "id-2"

    def test_empty_articles_list(self) -> None:
        cfg = make_config()
        cleaned = clean_articles([], cfg)
        assert cleaned == []


class TestCleanedToDictList:
    def test_serializable(self) -> None:
        cfg = make_config()
        articles = [make_raw(idx=1)]
        cleaned = clean_articles(articles, cfg)
        dicts = cleaned_to_dict_list(cleaned)
        assert isinstance(dicts, list)
        assert dicts[0]["article_id"] == "id-1"
        assert dicts[0]["related_sources"] == []
        json.dumps(dicts)  # must not raise
