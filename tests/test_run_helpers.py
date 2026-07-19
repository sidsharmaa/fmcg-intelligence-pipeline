# tests/test_run_helpers.py
"""Tests for run.py's company/deal-type detection helpers."""

from __future__ import annotations

from pipeline.run import _detect_companies, _detect_deal_type
from pipeline.utils.config import PipelineConfig


def make_config() -> PipelineConfig:
    cfg = PipelineConfig()
    cfg.fmcg_companies = ["Nestle", "FlavorSum", "S&S Flavors"]
    return cfg


class TestDetectCompanies:
    def test_matches_curated_seed_list(self) -> None:
        cfg = make_config()
        result = _detect_companies("Nestle to fully acquire yfood Labs GmbH", cfg)
        assert "Nestle" in result

    def test_matches_multiple_curated_names(self) -> None:
        cfg = make_config()
        result = _detect_companies("FlavorSum strengthens footprint with S&S Flavors deal", cfg)
        assert "FlavorSum" in result
        assert "S&S Flavors" in result

    def test_falls_back_to_capitalized_phrase_when_not_in_seed_list(self) -> None:
        """A real acquirer not on the seed list should still surface a name,
        not an empty list (the bug this test guards against: a business
        reader seeing "Companies: Unknown" for a deal that names the
        acquirer directly in the headline)."""
        cfg = make_config()
        result = _detect_companies(
            "Naturis Cosmetics raises Rs 100 cr in funding round led by Sharrp ventures",
            cfg,
        )
        assert result != []
        assert "Naturis Cosmetics" in result

    def test_fallback_trims_deal_verb_from_phrase(self) -> None:
        """'Vikas Khanna Invests in...' should extract 'Vikas Khanna',
        not 'Vikas Khanna Invests' — the verb must not be swept into the
        extracted name."""
        cfg = make_config()
        result = _detect_companies("Vikas Khanna Invests in New York's Kolkata Chai Co", cfg)
        assert "Vikas Khanna" in result
        assert not any("Invests" in name for name in result)

    def test_no_capitalized_phrase_returns_empty(self) -> None:
        cfg = make_config()
        result = _detect_companies("a quiet week in the sector with no notable deals", cfg)
        assert result == []


class TestDetectDealType:
    def test_matches_configured_keyword(self) -> None:
        cfg = PipelineConfig()
        cfg.deal_keywords = ["acquisition", "merger"]
        assert _detect_deal_type("Company announces acquisition of rival", cfg) == "acquisition"

    def test_returns_unknown_when_no_keyword_matches(self) -> None:
        cfg = PipelineConfig()
        cfg.deal_keywords = ["acquisition", "merger"]
        assert _detect_deal_type("Quarterly earnings beat expectations", cfg) == "unknown"
