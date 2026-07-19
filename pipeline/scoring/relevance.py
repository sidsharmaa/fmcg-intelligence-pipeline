# pipeline/scoring/relevance.py
"""Relevance filter: keyword check + LLM check.

Step 1 — Keyword check:
  Article title+snippet must contain at least one deal keyword
  AND at least one FMCG keyword OR company name.

Step 2 — LLM check:
  For articles passing Step 1, call the LLM to confirm the article
  is genuinely about an FMCG deal. Returns pass/fail + one-line reason.
"""

from __future__ import annotations

import re

import openai

from pipeline.cleaning.merger import CleanedArticle
from pipeline.utils.config import PipelineConfig
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# ── Keyword pre-filter ─────────────────────────────────────────────────────────

_DEAL_KW_RE = re.compile(
    r"\b(?:acqui(?:re|res|red|sition|ring)|merg(?:er|ers|ing|ed)|stake|"
    r"invest(?:s|ing|ed)?\s+in|funding\s+round|rais(?:e|es|ing|ed)\s+\$|"
    r"buy(?:s|ing)?\s|bought|tak(?:e|es|ing)\s+over|took\s+over|takeover|partnering|"
    r"deal)\b",
    re.IGNORECASE,
)
_FMCG_KW_RE = re.compile(
    r"\b(?:FMCG|consumer\s+goods|packaged\s+food|packaged\s+goods|"
    r"beverage|F&B|food\s+and\s+beverage|confectionery|chocolate|"
    r"personal\s+care|home\s+care|oral\s+care|baby\s+care|"
    r"cosmetics?|dairy|snack\s+food|soft\s+drink|"
    r"skin\s+care|hair\s+care|household|cleaning\s+products)\b",
    re.IGNORECASE,
)
_COMPANY_RE_CACHE: dict[str, re.Pattern] = {}


def _company_pattern(company: str, config: PipelineConfig) -> re.Pattern:
    """Return a compiled regex for a company name (cached)."""
    if company not in _COMPANY_RE_CACHE:
        escaped = re.escape(company)
        _COMPANY_RE_CACHE[company] = re.compile(escaped, re.IGNORECASE)
    return _COMPANY_RE_CACHE[company]


def keyword_check(article: CleanedArticle, config: PipelineConfig) -> bool:
    """
    Return True if article title+snippet contains a deal keyword
    AND (an FMCG keyword OR a known FMCG company name).
    """
    text = f"{article.title} {article.snippet}".lower()

    has_deal = bool(_DEAL_KW_RE.search(text))
    has_fmcg = bool(_FMCG_KW_RE.search(text))

    if not has_deal:
        return False
    if has_fmcg:
        return True

    # Fallback: check for FMCG company names
    for company in config.fmcg_companies:
        if _company_pattern(company, config).search(text):
            return True

    return False


# ── LLM relevance ─────────────────────────────────────────────────────────────

_LLM_PROMPT_TEMPLATE = """You are an FMCG deal analyst. Given the article below, answer:
1. Is this article about a completed or announced FMCG M&A, investment, or funding deal? (yes/no)
2. One sentence explaining why.

Article title: {title}
Article snippet: {snippet}

Respond in this exact format (no extra text):
RELEVANT: yes/no
REASON: <one sentence>"""


class RelevanceResult:
    """Result of the relevance assessment."""

    def __init__(self, score: str, reason: str) -> None:
        self.score = score  # "pass" or "fail"
        self.reason = reason


class LLMRelevanceChecker:
    """Call the LLM to assess whether an article is about an FMCG deal."""

    def __init__(self, config: PipelineConfig, mock_llm: bool = False) -> None:
        self.config = config
        self.mock_llm = mock_llm
        self.client = None if mock_llm else openai.OpenAI(
            api_key=config.llm_api_key,
            base_url=config.llm_base_url,
        )
        self.model = config.llm_model

    def _mock_check(self, article: CleanedArticle) -> RelevanceResult:
        """
        Deterministic stand-in for the real LLM call — reuses the same
        keyword signal as Step A rather than a fixed always-pass answer, so
        --mock-llm still produces a plausible pass/fail split for testing
        the pipeline end-to-end without API cost or a real key.
        """
        if keyword_check(article, self.config):
            return RelevanceResult(
                score="pass",
                reason="Mock LLM: keyword signal indicates an FMCG deal (--mock-llm).",
            )
        return RelevanceResult(
            score="fail",
            reason="Mock LLM: no FMCG deal signal detected (--mock-llm).",
        )

    def check(self, article: CleanedArticle) -> RelevanceResult:
        """
        Call the LLM with the article title and snippet.
        Returns RelevanceResult(score="pass"/"fail", reason=...).
        """
        if self.mock_llm:
            return self._mock_check(article)

        prompt = _LLM_PROMPT_TEMPLATE.format(
            title=article.title,
            snippet=article.snippet or "(no description available)",
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=60,
            )
            raw = response.choices[0].message.content or ""
        except Exception as exc:  # network error, auth error, etc.
            logger.warning(f"LLM call failed: {exc} — treating article as not relevant")
            return RelevanceResult(score="fail", reason=f"LLM error: {exc}")

        return self._parse_response(raw)

    def _parse_response(self, raw: str) -> RelevanceResult:
        """Parse LLM response into RelevanceResult."""
        relevant_line = ""
        reason_line = ""

        for line in raw.strip().splitlines():
            line = line.strip()
            if line.startswith("RELEVANT:"):
                relevant_line = line.split(":", 1)[1].strip().lower()
            elif line.startswith("REASON:"):
                reason_line = line.split(":", 1)[1].strip()

        if relevant_line == "yes":
            return RelevanceResult(score="pass", reason=reason_line)
        if relevant_line == "no":
            return RelevanceResult(score="fail", reason=reason_line)

        # Unparseable response — treat as not relevant
        logger.warning(f"Could not parse LLM response: {raw!r} — treating as fail")
        return RelevanceResult(
            score="fail", reason=f"Could not parse response: {raw[:50]}"
        )


# ── Full relevance pipeline ──────────────────────────────────────────────────────


def score_relevance(
    articles: list[CleanedArticle],
    config: PipelineConfig,
    mock_llm: bool = False,
) -> tuple[list[tuple[CleanedArticle, RelevanceResult]], int]:
    """
    Run the full relevance pipeline on a list of articles:
      1. Keyword pre-filter (fast, no cost)
      2. LLM check for articles passing Step 1

    Returns:
      - List of (article, RelevanceResult) for all articles that
        passed both checks (score == "pass").
      - Step A pass count (int) for funnel logging.
    """
    llm_checker = LLMRelevanceChecker(config, mock_llm=mock_llm)
    passed: list[tuple[CleanedArticle, RelevanceResult]] = []

    # Count Step A passes once, before the loop
    step_a_passed = 0
    for article in articles:
        if keyword_check(article, config):
            step_a_passed += 1

    logger.info(f"[STEP_A] {step_a_passed}/{len(articles)} articles passed keyword check")

    for article in articles:
        # Step 1: keyword check
        if not keyword_check(article, config):
            logger.info(f"[STEP_A_FAIL] {article.title[:80]}")
            continue

        # Step 2: LLM check
        result = llm_checker.check(article)
        logger.info(
            f"LLM relevance: {result.score} — {article.title[:50]} "
            f"(reason: {result.reason[:60]})"
        )

        if result.score == "pass":
            passed.append((article, result))

    logger.info(
        f"Relevance filter: {len(passed)}/{len(articles)} articles passed "
        f"(keyword + LLM checks)"
    )
    return passed, step_a_passed
