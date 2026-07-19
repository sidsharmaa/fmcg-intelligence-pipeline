# Pipeline Logic

Four stages, run in order. Kept intentionally simple — rule-based checks first,
LLM used only where judgment is genuinely needed (relevance nuance, summarization).

## 1. Ingestion

- Query public news sources (news search API / RSS) with a fixed set of search
  terms: `"acquisition"`, `"merger"`, `"funding round"`, `"invests in"`, `"stake"`
  combined with FMCG-sector keywords (`FMCG`, `consumer goods`, `packaged food`,
  `beverage`, `personal care`, plus a short list of well-known FMCG companies).
- RSS feeds return all recent articles; no local keyword pre-filter is applied —
  all entries proceed directly to the Stage 4 (keyword check) gate.
- **Active RSS feeds (11 total, confirmed accessible Jul 17, 2026):**
  - India: Livemint, ET Industry RSS, ET Manufacturing FMCG,
    ET Manufacturing Food Beverages, ET Manufacturing Recent.
  - Global FMCG trade: Just Food, FoodNavigator.
  - Food Business News: M&A, Private Equity, Beverage, Latest.
  - ET Retail sub-feeds (`retail.economictimes.indiatimes.com`) are 403-blocked
    and not used.
- Time window is configurable (default: last 7 days).
- Store each result as a raw record: `title, url, source, published_date, snippet`.

## 2. Cleaning (de-duplication)

Two layers, cheapest check first:

1. **Exact/near-exact match** — normalize title (lowercase, strip punctuation)
   and compare; drop exact matches and same-URL duplicates outright.
2. **Near-duplicate match** — many outlets re-report the same deal with
   different wording. Compute text similarity between titles+snippets
   (e.g. TF-IDF cosine similarity or simple embedding similarity). Above a
   threshold (e.g. 0.85), treat as the same story.
3. When a group of near-duplicates is found, **keep one representative
   record** — prefer the earliest-published, most credible source (see below)
   — and merge the rest into a `related_sources` list for transparency.

This is a heuristic, not perfect matching — the threshold is a tunable
assumption (see `ASSUMPTIONS.md`).

## 3. Scoring

**Relevance filter** — two checks combined:
- *Keyword check*: does the article contain both a deal-type keyword and an
  FMCG-sector keyword/company name? Filters out obvious noise fast and cheap.
- *LLM relevance check*: for articles that pass the keyword check, an LLM call
  confirms (yes/no + one-line reason) that the article is actually about a
  completed/announced FMCG deal — not, say, a stock analyst note or unrelated
  mention. This catches false positives keyword matching alone would miss.

Only articles passing both checks proceed to scoring output.

**Credibility check** — a simple tiering, not a deep trust model:
- **Tier 1 (high)**: major wire services and business press (e.g. Reuters,
  Bloomberg, Financial Times, WSJ) and official company press releases.
- **Tier 2 (medium)**: established trade/business publications (e.g.
  Economic Times, Food Dive, industry trade press).
- **Tier 3 (low)**: aggregators, blogs, or unrecognized domains — included but
  flagged, and never used as the sole source for a deal. This is enforced,
  not just asserted: a Tier-3 deal reported by only one outlet
  (`source_count == 1`, no corroborating entries in `related_sources`) is
  excluded from the newsletter's main body and demoted to "Worth Watching"
  instead (see `newsletter/assembler.py::_is_unconfirmed_low_tier`). A
  Tier-3 deal corroborated by a second outlet is unaffected.
- Tiering is a static lookup list of known domains, not a dynamic reputation
  score — kept simple by design.

Each surviving record gets: `relevance_score (pass/fail + reason)`,
`credibility_tier (1-3)`.

## 4. Newsletter generation

- Take the top N deals (by recency and credibility tier) for the period.
- For each, an LLM drafts a 2-3 sentence summary: **who, what, deal size (if
  disclosed), why it matters** — sourced only from the cleaned/scored record,
  not re-fetched text, to avoid drift from the verified source.
- Assembled into a short structured newsletter:
  - Header (period covered, number of deals found)
  - One section per deal: headline, companies, deal type, value (if known),
    1-line takeaway, source + credibility tier
  - Optional "worth watching" section for Tier 3 items that didn't make the
    cut but may be worth monitoring
- Exported to docx/xlsx/pptx alongside the raw CSV/JSON.

## Data schema (raw + scored export)

| Field | Description |
|---|---|
| `deal_id` | generated ID for the deduplicated deal |
| `title` | representative headline |
| `companies` | parties involved (extracted) |
| `deal_type` | acquisition / merger / stake / investment / funding |
| `deal_value` | disclosed value, if any |
| `published_date` | date of representative article |
| `source` | representative source name + URL |
| `related_sources` | list of other outlets reporting the same deal |
| `relevance_score` | pass/fail + short reason |
| `credibility_tier` | 1 / 2 / 3 |
| `source_count` | number of outlets reporting this story (1 + `related_sources`); gates single-sourced Tier-3 deals out of the newsletter body |
| `summary` | LLM-drafted 2-3 sentence summary used in the newsletter |
