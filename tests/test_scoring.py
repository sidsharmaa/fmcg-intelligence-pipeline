# tests/test_scoring.py
"""Unit tests for the scoring stage (Phase 4)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from pipeline.cleaning.merger import CleanedArticle
from pipeline.scoring.credibility import (
    CredibilityResult,
    get_credibility_tier,
    score_all,
)
from pipeline.scoring.relevance import (
    LLMRelevanceChecker,
    RelevanceResult,
    keyword_check,
    score_relevance,
)
from pipeline.utils.config import PipelineConfig


def make_cleaned(
    idx: int,
    title: str,
    snippet: str = "A valid snippet",
    source_domain: str = "example.com",
    published_date: str = "2026-07-10",
) -> CleanedArticle:
    """Factory to create a CleanedArticle with unique IDs."""
    return CleanedArticle(
        article_id=f"art-{idx}",
        title=title,
        url=f"https://{source_domain}/article-{idx}",
        snippet=snippet,
        source=f"Source {idx}",
        source_domain=source_domain,
        published_date=published_date,
        fetched_at="2026-07-16T00:00:00Z",
        related_sources=[],
    )


class TestKeywordCheck:
    """Tests for the keyword-based pre-filter."""

    def test_passes_with_deal_and_fmcg_kw(self) -> None:
        config = PipelineConfig()
        article = make_cleaned(
            1,
            title="Nestle acquisition of FreshFoods Ltd",
            snippet="Nestle announces acquisition of FreshFoods Ltd in the FMCG sector",
        )
        assert keyword_check(article, config) is True

    def test_passes_with_deal_and_company_name(self) -> None:
        config = PipelineConfig()
        article = make_cleaned(
            2,
            title="Unilever buys D2C brand",
            snippet="Unilever completes acquisition of a direct-to-consumer brand",
        )
        assert keyword_check(article, config) is True

    def test_fails_without_deal_keyword(self) -> None:
        config = PipelineConfig()
        article = make_cleaned(
            3,
            title="Nestle reports quarterly earnings",
            snippet="Nestle posts strong earnings in the FMCG sector",
        )
        assert keyword_check(article, config) is False

    def test_fails_without_fmcg_signal(self) -> None:
        config = PipelineConfig()
        article = make_cleaned(
            4,
            title="Tech giant acquisition",
            snippet="A large tech company acquires a startup",
        )
        assert keyword_check(article, config) is False

    def test_fails_with_company_only_no_deal(self) -> None:
        config = PipelineConfig()
        article = make_cleaned(
            5,
            title="Nestle in the news",
            snippet="Nestle is featured in today's business news",
        )
        assert keyword_check(article, config) is False


class TestCredibilityTiering:
    """Tests for static domain credibility tiering."""

    def test_tier1_reuters(self) -> None:
        config = PipelineConfig()
        result = get_credibility_tier("reuters.com", config)
        assert result.tier_label == "tier1"
        assert result.tier_score == 3

    def test_tier1_bloomberg(self) -> None:
        config = PipelineConfig()
        result = get_credibility_tier("bloomberg.com", config)
        assert result.tier_label == "tier1"
        assert result.tier_score == 3

    def test_tier2_economictimes(self) -> None:
        config = PipelineConfig()
        result = get_credibility_tier("economictimes.indiatimes.com", config)
        assert result.tier_label == "tier2"
        assert result.tier_score == 2

    def test_tier2_fooddive(self) -> None:
        config = PipelineConfig()
        result = get_credibility_tier("fooddive.com", config)
        assert result.tier_label == "tier2"
        assert result.tier_score == 2

    def test_tier3_unknown_domain(self) -> None:
        config = PipelineConfig()
        result = get_credibility_tier("some-random-blog.com", config)
        assert result.tier_label == "tier3"
        assert result.tier_score == 1

    def test_subdomain_tier1(self) -> None:
        config = PipelineConfig()
        result = get_credibility_tier("www.reuters.com", config)
        assert result.tier_label == "tier1"

    def test_score_all_assigns_all_tiers(self) -> None:
        config = PipelineConfig()
        articles = [
            make_cleaned(1, "Reuters Article", source_domain="reuters.com"),
            make_cleaned(2, "Food Dive Article", source_domain="fooddive.com"),
            make_cleaned(3, "Random Blog", source_domain="randomblog.com"),
        ]
        results = score_all(articles, config)
        labels = {r.tier_label for _, r in results}
        assert labels == {"tier1", "tier2", "tier3"}

    def test_tier1_globenewswire(self) -> None:
        """Added after auditing real ingestion output — 12 hits with no
        tier assigned prior to this fix (raw_articles.json source_domain
        distribution)."""
        config = PipelineConfig()
        result = get_credibility_tier("globenewswire.com", config)
        assert result.tier_label == "tier1"

    def test_tier2_wwd_and_outlookbusiness(self) -> None:
        """Trade press observed in real output with no tier assigned prior
        to this fix."""
        config = PipelineConfig()
        assert get_credibility_tier("wwd.com", config).tier_label == "tier2"
        assert get_credibility_tier("outlookbusiness.com", config).tier_label == "tier2"

    def test_tier2_ecoonomictimes_manufacturing_subdomain(self) -> None:
        """The highest-volume real domain observed (60 hits) is a subdomain
        of economictimes.indiatimes.com — confirm substring match still
        catches it correctly."""
        config = PipelineConfig()
        result = get_credibility_tier(
            "manufacturing.economictimes.indiatimes.com", config
        )
        assert result.tier_label == "tier2"


class TestRelevanceResult:
    """Tests for RelevanceResult dataclass."""

    def test_pass_result(self) -> None:
        result = RelevanceResult(score="pass", reason="Article is about FMCG acquisition")
        assert result.score == "pass"
        assert result.reason == "Article is about FMCG acquisition"

    def test_fail_result(self) -> None:
        result = RelevanceResult(score="fail", reason="Not about FMCG deals")
        assert result.score == "fail"
        assert result.reason == "Not about FMCG deals"


class TestCredibilityResult:
    """Tests for CredibilityResult dataclass."""

    def test_tier1_result(self) -> None:
        result = CredibilityResult(tier_label="tier1", tier_score=3)
        assert result.tier_label == "tier1"
        assert result.tier_score == 3

    def test_tier3_result(self) -> None:
        result = CredibilityResult(tier_label="tier3", tier_score=1)
        assert result.tier_label == "tier3"
        assert result.tier_score == 1


def _mock_llm_response(content: str) -> MagicMock:
    """Build a fake OpenAI chat.completions.create() response."""
    response = MagicMock()
    response.choices = [MagicMock(message=MagicMock(content=content))]
    return response


class TestLLMRelevanceChecker:
    """Tests for the Step B LLM relevance check — mocked, no real API calls.

    This is the most judgment-heavy part of the relevance pipeline and had
    zero test coverage; these tests cover the parse paths (pass/fail/
    unparseable) and the fail-safe behavior on API errors.
    """

    def test_parses_relevant_yes(self) -> None:
        config = PipelineConfig()
        with patch("pipeline.scoring.relevance.openai.OpenAI") as mock_openai:
            mock_client = MagicMock()
            mock_client.chat.completions.create.return_value = _mock_llm_response(
                "RELEVANT: yes\nREASON: Nestle announced acquisition of a dairy brand."
            )
            mock_openai.return_value = mock_client

            checker = LLMRelevanceChecker(config)
            article = make_cleaned(1, "Nestle acquires dairy brand")
            result = checker.check(article)

        assert result.score == "pass"
        assert "acquisition" in result.reason.lower()

    def test_parses_relevant_no(self) -> None:
        config = PipelineConfig()
        with patch("pipeline.scoring.relevance.openai.OpenAI") as mock_openai:
            mock_client = MagicMock()
            mock_client.chat.completions.create.return_value = _mock_llm_response(
                "RELEVANT: no\nREASON: This is a quarterly earnings report, not a deal."
            )
            mock_openai.return_value = mock_client

            checker = LLMRelevanceChecker(config)
            article = make_cleaned(2, "Nestle reports quarterly earnings")
            result = checker.check(article)

        assert result.score == "fail"
        assert "earnings" in result.reason.lower()

    def test_unparseable_response_defaults_to_fail(self) -> None:
        """A malformed LLM response must fail safe (never silently pass)."""
        config = PipelineConfig()
        with patch("pipeline.scoring.relevance.openai.OpenAI") as mock_openai:
            mock_client = MagicMock()
            mock_client.chat.completions.create.return_value = _mock_llm_response(
                "I'm not sure how to answer that."
            )
            mock_openai.return_value = mock_client

            checker = LLMRelevanceChecker(config)
            article = make_cleaned(3, "Ambiguous article")
            result = checker.check(article)

        assert result.score == "fail"
        assert "could not parse" in result.reason.lower()

    def test_api_exception_defaults_to_fail(self) -> None:
        """A network/auth error must fail safe, not raise or silently pass."""
        config = PipelineConfig()
        with patch("pipeline.scoring.relevance.openai.OpenAI") as mock_openai:
            mock_client = MagicMock()
            mock_client.chat.completions.create.side_effect = ConnectionError("boom")
            mock_openai.return_value = mock_client

            checker = LLMRelevanceChecker(config)
            article = make_cleaned(4, "Some article")
            result = checker.check(article)

        assert result.score == "fail"
        assert "llm error" in result.reason.lower()

    def test_mock_llm_flag_never_calls_real_client(self) -> None:
        """--mock-llm must not construct a real openai.OpenAI client at all —
        this is the fix for the previously dead/unwired --mock-llm flag."""
        config = PipelineConfig()
        with patch("pipeline.scoring.relevance.openai.OpenAI") as mock_openai:
            checker = LLMRelevanceChecker(config, mock_llm=True)
            article = make_cleaned(
                5,
                "Nestle acquisition of dairy brand",
                snippet="Nestle announces acquisition in the FMCG dairy sector",
            )
            result = checker.check(article)

        mock_openai.assert_not_called()
        assert result.score == "pass"
        assert "mock" in result.reason.lower()

    def test_mock_llm_reuses_keyword_signal_for_pass_fail_split(self) -> None:
        """Mock mode should still produce a plausible pass/fail split (not
        an unconditional pass) by reusing the Step A keyword signal."""
        config = PipelineConfig()
        checker = LLMRelevanceChecker(config, mock_llm=True)

        relevant = make_cleaned(
            6,
            "Unilever acquisition of D2C brand",
            snippet="Unilever completes acquisition of a personal care brand",
        )
        irrelevant = make_cleaned(7, "Weather forecast", snippet="Sunny all week")

        assert checker.check(relevant).score == "pass"
        assert checker.check(irrelevant).score == "fail"

    def test_score_relevance_end_to_end_with_mocked_llm(self) -> None:
        """Step A (keyword) + Step B (mocked LLM) wired together via
        score_relevance(), confirming articles failing Step A never reach
        the LLM and articles passing both steps are returned."""
        config = PipelineConfig()
        articles = [
            make_cleaned(
                1,
                "Nestle acquisition of dairy brand",
                snippet="Nestle announces acquisition in the FMCG dairy sector",
            ),
            make_cleaned(
                2,
                "Weather forecast for the weekend",
                snippet="Sunny with a chance of rain",
            ),
        ]
        with patch("pipeline.scoring.relevance.openai.OpenAI") as mock_openai:
            mock_client = MagicMock()
            mock_client.chat.completions.create.return_value = _mock_llm_response(
                "RELEVANT: yes\nREASON: Confirmed FMCG acquisition."
            )
            mock_openai.return_value = mock_client

            passed, step_a_passed = score_relevance(articles, config)

        assert step_a_passed == 1
        assert len(passed) == 1
        assert passed[0][0].article_id == "art-1"
        assert mock_client.chat.completions.create.call_count == 1
