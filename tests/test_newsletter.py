# tests/test_newsletter.py
"""Unit tests for the newsletter generation stage (Phase 5)."""

from __future__ import annotations

from unittest.mock import patch

from pipeline.newsletter.summarizer import (
    extract_deal_value,
    summarize_deals,
    Summarizer,
)
from pipeline.newsletter.assembler import (
    DealSection,
    NewsletterData,
    WorthWatchingItem,
    _deal_type_rank,
    build_newsletter,
    newsletter_to_dict_list,
)
from pipeline.scoring import ScoredDeal


# ── Fixtures ───────────────────────────────────────────────────────────────────

def make_deal(
    idx: int,
    relevance_score: str = "pass",
    tier_label: str = "tier1",
    tier_score: int = 3,
    deal_type: str = "acquisition",
    deal_value: str = "",
    published_date: str = "2026-07-15",
    companies: list[str] | None = None,
    snippet: str = "Unilever acquires BrandCo for $2bn in the FMCG sector",
    source_count: int = 1,
) -> ScoredDeal:
    """Factory to create a ScoredDeal for testing."""
    return ScoredDeal(
        article_id=f"art-{idx}",
        title=f"Unilever acquisition of BrandCo {idx}",
        snippet=snippet,
        url=f"https://reuters.com/article-{idx}",
        companies=companies or ["Unilever"],
        deal_type=deal_type,
        deal_value=deal_value,
        published_date=published_date,
        source="Reuters",
        source_domain="reuters.com",
        credibility_tier=tier_score,
        credibility_label=tier_label,
        relevance_score=relevance_score,
        relevance_reason="Confirmed FMCG acquisition",
        summary="",  # Phase 5 fills this
        fetched_at="2026-07-16T00:00:00Z",
        source_count=source_count,
    )


# ── Deal value extraction ───────────────────────────────────────────────────────

class TestExtractDealValue:
    def test_dollar_bn(self) -> None:
        assert extract_deal_value("Unilever buys FreshFoods for $2.5bn") == "$2.5bn"

    def test_dollar_m(self) -> None:
        assert extract_deal_value("Nestle invests $500m in new facility") == "$500m"

    def test_rupee_crore(self) -> None:
        assert extract_deal_value("Hindustan Unilever buys brand for ₹200 crore") == "₹200 crore"

    def test_pound_m(self) -> None:
        assert extract_deal_value("Unilever acquires brand for £150m") == "£150m"


# ── Mock LLM summarizer ──────────────────────────────────────────────────────

class TestMockLLMSummarizer:
    """Tests for the --mock-llm path — previously a dead/unwired CLI flag
    that had no effect on the pipeline; now verified to bypass the real
    OpenAI client entirely."""

    def test_mock_llm_never_calls_real_client(self) -> None:
        from pipeline.utils.config import PipelineConfig

        config = PipelineConfig()
        with patch("pipeline.newsletter.summarizer.openai.OpenAI") as mock_openai:
            summarizer = Summarizer(config, mock_llm=True)
            deal = make_deal(1)
            result = summarizer.summarize_one(deal)

        mock_openai.assert_not_called()
        assert result.summary != ""
        assert "mock summary" in result.summary.lower()

    def test_mock_llm_summary_reflects_deal_fields(self) -> None:
        from pipeline.utils.config import PipelineConfig

        config = PipelineConfig()
        summarizer = Summarizer(config, mock_llm=True)
        deal = make_deal(2, companies=["Nestle"], deal_type="acquisition")
        result = summarizer.summarize_one(deal)

        assert "Nestle" in result.summary
        assert "acquisition" in result.summary

    def test_summarize_deals_with_mock_llm_flag(self) -> None:
        """summarize_deals(mock_llm=True) should populate every passing
        deal's summary without touching the real API."""
        from pipeline.utils.config import PipelineConfig

        config = PipelineConfig()
        deals = [make_deal(3, relevance_score="pass"), make_deal(4, relevance_score="fail")]

        with patch("pipeline.newsletter.summarizer.openai.OpenAI") as mock_openai:
            summarized = summarize_deals(deals, config, mock_llm=True)

        mock_openai.assert_not_called()
        assert summarized[0].summary != ""
        assert summarized[1].summary == ""  # fail-scored deals are untouched

    def test_summarize_one_preserves_source_count(self) -> None:
        """summarize_one() rebuilds a new ScoredDeal — every field on the input,
        including source_count, must survive the round-trip. Regression test:
        source_count was silently dropped (reset to the dataclass default) here
        once, which would have neutered the assembler's single-source Tier-3
        gate for every deal that went through Phase 5 summarization."""
        from pipeline.utils.config import PipelineConfig

        config = PipelineConfig()
        summarizer = Summarizer(config, mock_llm=True)
        deal = make_deal(5, source_count=3)
        result = summarizer.summarize_one(deal)

        assert result.source_count == 3

    def test_billion_suffix(self) -> None:
        assert extract_deal_value("PepsiCo deal worth 5.5bn announced") == "$5.5bn"

    def test_million_suffix(self) -> None:
        assert extract_deal_value("Britannia raises 300million in funding") == "$300m"

    def test_no_value(self) -> None:
        assert extract_deal_value("Unilever announces new partnership") == ""


# ── Deal type ranking ─────────────────────────────────────────────────────────

class TestDealTypeRank:
    def test_acquisition_first(self) -> None:
        assert _deal_type_rank("acquisition") == 1

    def test_merger_second(self) -> None:
        assert _deal_type_rank("merger") == 2

    def test_stake_third(self) -> None:
        assert _deal_type_rank("stake") == 3

    def test_funding_round(self) -> None:
        assert _deal_type_rank("funding round") == 4

    def test_unknown_last(self) -> None:
        assert _deal_type_rank("unknown") == 5
        assert _deal_type_rank("") == 5


# ── Assembler ──────────────────────────────────────────────────────────────────

class TestBuildNewsletter:
    def test_empty_deals(self) -> None:
        nl = build_newsletter([], period_start="2026-07-01", period_end="2026-07-07")
        assert nl.total_deals == 0
        assert nl.deal_sections == []
        assert nl.worth_watching == []

    def test_only_relevant_deals(self) -> None:
        deal_fail = make_deal(1, relevance_score="fail")
        deal_pass = make_deal(2, relevance_score="pass")
        nl = build_newsletter([deal_fail, deal_pass], "2026-07-01", "2026-07-07")
        assert nl.total_deals == 1
        assert len(nl.deal_sections) == 1

    def test_sorted_tier1_first(self) -> None:
        # Tier-3 deal is corroborated (source_count=2) so it stays eligible for the
        # main body — a single-sourced Tier-3 would be excluded (see
        # test_single_source_tier3_excluded_from_main_body below).
        t3 = make_deal(1, tier_label="tier3", tier_score=1, source_count=2)
        t1 = make_deal(2, tier_label="tier1", tier_score=3)
        t2 = make_deal(3, tier_label="tier2", tier_score=2)
        nl = build_newsletter([t3, t1, t2], "2026-07-01", "2026-07-07")
        assert nl.deal_sections[0].tier_label == "tier1"
        assert nl.deal_sections[1].tier_label == "tier2"
        assert nl.deal_sections[2].tier_label == "tier3"

    def test_single_source_tier3_excluded_from_main_body(self) -> None:
        """A Tier-3 deal reported by only one outlet is corroboration-free and
        must never be presented as a full write-up — it's demoted to Worth
        Watching regardless of top_n (PIPELINE.md credibility rule)."""
        t3_single = make_deal(1, tier_label="tier3", tier_score=1, source_count=1)
        t1 = make_deal(2, tier_label="tier1", tier_score=3)
        nl = build_newsletter([t3_single, t1], "2026-07-01", "2026-07-07", top_n=10)
        assert len(nl.deal_sections) == 1
        assert nl.deal_sections[0].tier_label == "tier1"
        assert any(ww.title == t3_single.title for ww in nl.worth_watching)

    def test_multi_source_tier3_included_in_main_body(self) -> None:
        """A Tier-3 deal corroborated by multiple outlets is not single-sourced
        and competes for the main body normally."""
        t3_multi = make_deal(1, tier_label="tier3", tier_score=1, source_count=3)
        nl = build_newsletter([t3_multi], "2026-07-01", "2026-07-07", top_n=10)
        assert len(nl.deal_sections) == 1
        assert nl.deal_sections[0].tier_label == "tier3"

    def test_top_n_limit(self) -> None:
        deals = [make_deal(i, tier_label="tier1", tier_score=3) for i in range(15)]
        nl = build_newsletter(deals, "2026-07-01", "2026-07-07", top_n=5)
        assert len(nl.deal_sections) == 5

    def test_worth_watching_tier2_above_cutoff(self) -> None:
        """Tier-2 deals beyond top-N go into worth-watching."""
        t1 = make_deal(1, tier_label="tier1", tier_score=3)
        t2_deals = [make_deal(i, tier_label="tier2", tier_score=2) for i in range(2, 12)]
        nl = build_newsletter([t1] + t2_deals, "2026-07-01", "2026-07-07", top_n=5)
        # 5 tier-1 in main body, 6 tier-2 worth-watching
        assert len(nl.deal_sections) == 5
        assert len(nl.worth_watching) == 6

    def test_tier_counts(self) -> None:
        t1 = make_deal(1, tier_label="tier1", tier_score=3)
        t2 = make_deal(2, tier_label="tier2", tier_score=2)
        t3 = make_deal(3, tier_label="tier3", tier_score=1)
        nl = build_newsletter([t1, t2, t3], "2026-07-01", "2026-07-07")
        assert nl.tier1_count == 1
        assert nl.tier2_count == 1
        assert nl.tier3_count == 1


class TestNewsletterToDictList:
    def test_serializes_correctly(self) -> None:
        deal = make_deal(1, companies=["Unilever", "Nestle"])
        deal_section = DealSection(
            title=deal.title,
            companies=deal.companies,
            companies_str="Unilever + Nestle",
            deal_type="acquisition",
            deal_value="$2bn",
            published_date="2026-07-15",
            source="Reuters",
            source_domain="reuters.com",
            tier_label="tier1",
            tier_score=3,
            summary="A major acquisition.",
            url=deal.url,
            source_count=1,
        )
        nl = NewsletterData(
            period_start="2026-07-01",
            period_end="2026-07-07",
            published_date="July 16, 2026",
            total_deals=1,
            tier1_count=1,
            tier2_count=0,
            tier3_count=0,
            deal_sections=[deal_section],
            worth_watching=[],
        )
        rows = newsletter_to_dict_list(nl)
        assert len(rows) == 1
        assert rows[0]["companies"] == "Unilever + Nestle"
        assert rows[0]["deal_value"] == "$2bn"
        assert rows[0]["credibility_label"] == "tier1"
