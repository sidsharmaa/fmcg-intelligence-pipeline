# Assumptions & Limitations

Kept explicit so a reader can judge how much to trust the output — this is a
demo-grade pipeline, not a production news desk.

- **News sources are public and free-tier only.** No paid data feeds (e.g.
  Mergermarket, PitchBook). This limits coverage to what's publicly reported,
  and disclosed deal values may be missing or approximate.
- **Near-duplicate detection uses a similarity threshold**, not semantic deal
  matching. Two genuinely different deals with similar wording (e.g. two
  unrelated "X invests in Indian dairy startup" stories) could theoretically
  be merged incorrectly. Threshold is tuned conservatively to favor keeping
  distinct stories separate over over-merging.
- **Credibility tiering is a static domain list**, not a live reputation
  score. A Tier 3 source isn't necessarily unreliable — it just isn't on the
  known-outlet list yet.
- **Relevance filtering can miss non-English or region-specific coverage**
  depending on the underlying news API's language/region coverage.
- **"Recent" is a rolling window** (default 7 days), not continuous real-time
  monitoring — the demo runs on-demand rather than via a background scheduler.
- **LLM-drafted summaries are grounded only in the cleaned/scored record**
  (title, snippet, source), not the full article text, to keep the pipeline
  fast and avoid needing full-text scraping rights for every source.
- **No deduplication across pipeline runs** — running the pipeline twice in
  the same window may resurface the same deals; this is acceptable for a
  demo but would need a persistent store for production use.
- **FMCG scope: brand-owner M&A and investment only.** The pipeline targets
  deals involving FMCG brand manufacturers and their parent groups
  (e.g. Nestlé, Unilever, PepsiCo, Hindustan Unilever, Dabur, Marico,
  Kraft Heinz, General Mills). B2B ingredient suppliers (e.g. Ingredion,
  IFF) and grocery/retailer consolidation (e.g. Kroger) are generally out
  of scope by category. Scope is enforced by the company name list and LLM
  Step B relevance check; widening it requires adding relevant company names
  and updating this assumption.
- **Credibility is enforced, not just declared.** Tier-3 sources are
  included but a Tier-3 deal reported by only one outlet (no corroborating
  `related_sources`) is excluded from the newsletter's main body and
  demoted to "Worth Watching" instead — this is checked in code
  (`newsletter/assembler.py::_is_unconfirmed_low_tier`), not just a
  documentation claim. A Tier-3 deal corroborated by a second outlet is
  unaffected. Every deal's corroboration count (`source_count`) is written
  to `scored_deals.json`/`.csv` and shown in the exported newsletter
  ("Corroboration: N outlets") for transparency.
- **Source coverage has geographic gaps.** The 7 RSS feeds (Livemint, Just
  Food, Food Business News M&A/PE/Beverage/Latest, FoodNavigator) carry
  US, UK and broad food-industry coverage. Indian domestic PE/stake deals
  (e.g. Abakkus acquiring Ananta, Phitku) and LatAm deals (e.g.
  Zanchetta/Ceratti) may not appear in these feeds — this is a source
  coverage gap, not a filter logic gap. Adding India- and LatAm-specific
  feeds would address it independently of the keyword logic.
