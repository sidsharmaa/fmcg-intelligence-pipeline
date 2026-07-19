# FMCG Deal Intelligence — Architecture

> This document is derived from the current codebase, not from planning docs — every claim below was checked against the source file it describes. If this document and the code ever disagree in the future, trust the code and treat this as stale.

## 1. System Overview

**What it does:** scans public news sources for recent FMCG (Fast-Moving Consumer Goods) M&A, investment, and funding activity, removes duplicate/near-duplicate coverage of the same story, filters for genuine relevance and source credibility, and produces a short newsletter plus raw data exports.

**What it's made of, top to bottom:**

| Layer | Path | Technology | Role |
|---|---|---|---|
| Pipeline | `pipeline/` | Python 3.12 | Does the actual work: ingest → clean → score → generate newsletter. Runnable standalone via CLI. |
| API | `api/` | FastAPI | Reads the pipeline's output files off disk and serves them as JSON to the frontend; can also launch a pipeline run as a subprocess. |
| Frontend | `app/` | React 19 + TypeScript + Vite + Tailwind | Dashboard that visualizes pipeline output and lets a user trigger a run. |

The pipeline has no dependency on the API or frontend — `python pipeline/run.py` works standalone and is the primary deliverable. The API and frontend are a **demo/showcase layer** on top of it, per the assignment's ask for a demo app.

**Core design principle:** rule-based checks first, LLM only where genuine judgment is required (relevance confirmation, summarization). This keeps cost and latency predictable — a typical run makes on the order of 10-20 LLM calls total, not one per article.

## 2. High-Level Architecture

```mermaid
flowchart TD
    subgraph sources["News Sources"]
        NA[NewsAPI]
        GN[GNews]
        RSS["11 RSS feeds"]
    end

    subgraph pipeline["pipeline/ — python pipeline/run.py"]
        ING["Ingestion\nfetcher.py + normalizer.py"]
        CLN["Cleaning\ndedup.py + merger.py"]
        SCR["Scoring\nrelevance.py + credibility.py"]
        NWS["Newsletter\nsummarizer.py + assembler.py + exporter.py"]
        ING --> CLN --> SCR --> NWS
    end

    LLM["LLM API\n(OpenAI-compatible)"]

    NA & GN & RSS --> ING
    SCR -.->|"relevance check\n1 call/article"| LLM
    NWS -.->|"summary + value\n1 call/deal"| LLM

    subgraph outputs["Generated files"]
        RAWJ["data/raw_articles.json"]
        CLNJ["data/cleaned_articles.json"]
        SCRJ["data/scored_deals.json + .csv"]
        NLD["newsletter/*.docx .xlsx .pptx"]
    end

    ING --> RAWJ
    CLN --> CLNJ
    SCR --> SCRJ
    NWS --> NLD

    subgraph demo["Demo layer (optional)"]
        API["api/ — FastAPI"]
        WEB["app/ — React dashboard"]
        API -->|reads| RAWJ & CLNJ & SCRJ & NLD
        API -->|"POST /api/execution/start\nspawns as subprocess"| pipeline
        WEB <-->|REST + polling| API
    end
```

**Why this shape:** each pipeline stage reads the previous stage's output and writes its own — there's no shared mutable state between stages, no message queue, no database. This is a deliberate "minimal pipeline" choice (see `ASSUMPTIONS.md`): a demo doesn't need infrastructure a cron job and four Python modules can't already provide.

## 3. Directory Structure

```
.
├── pipeline/                # The system. Runnable standalone: python pipeline/run.py
│   ├── run.py               #   CLI entry point, orchestrates all 4 phases in order
│   ├── ingestion/
│   │   ├── fetcher.py        #   NewsAPI -> GNews -> RSS cascade (ArticleFetcher)
│   │   ├── normalizer.py     #   FetchedArticle -> RawArticle; HTML-unescapes text
│   │   └── query_builder.py  #   Builds the ~40 NewsAPI/GNews search queries
│   ├── cleaning/
│   │   ├── dedup.py          #   exact_dedup() + TF-IDF near-duplicate clustering
│   │   └── merger.py         #   Picks cluster representative, builds CleanedArticle
│   ├── scoring/
│   │   ├── relevance.py      #   keyword_check() + LLMRelevanceChecker
│   │   └── credibility.py    #   Static domain -> tier lookup
│   ├── newsletter/
│   │   ├── summarizer.py     #   Deal-value regex + LLM 2-3 sentence summary
│   │   ├── assembler.py      #   Sorts, applies the single-source Tier-3 gate, builds NewsletterData
│   │   └── exporter.py       #   Writes DOCX / XLSX / PPTX
│   └── utils/
│       ├── config.py         #   PipelineConfig — all settings, env-var driven
│       └── logger.py         #   Structured stdout logger (text or JSON)
│
├── api/                      # FastAPI demo backend
│   ├── main.py                #   Route definitions
│   ├── services.py            #   Reads data/*.json off disk, shapes API responses, runs subprocess
│   └── schemas.py             #   ok()/fail() envelope helpers
│
├── app/                      # React frontend (see app/README.md)
│   └── src/{pages,components,hooks,store,api,types}/
│
├── data/                      # Pipeline output — committed, these ARE the "raw data" deliverable
│   ├── raw_articles.json      #   Phase 1 output (all fetched articles, pre-cleaning)
│   ├── cleaned_articles.json  #   Phase 2 output (post de-dup)
│   ├── scored_deals.json      #   Phase 3 output (relevance + credibility scored)
│   └── scored_deals.csv       #   Same data as scored_deals.json, CSV form
│
├── newsletter/                 # Phase 4 output — committed, the newsletter deliverable
│   └── fmcg_deals_newsletter.{docx,xlsx,pptx}
│
├── tests/                      # pytest suite — pipeline/scoring/cleaning/newsletter logic
│
├── requirements.txt
├── .env / .env.example
├── README.md                    # Start here
├── architecture.md              # This file
├── PIPELINE.md                  # De-dup/relevance/credibility logic, assignment-facing summary
└── ASSUMPTIONS.md               # Explicit scope decisions and known limitations
```

## 4. Data Flow — Phase by Phase

### Phase 1 — Ingestion (`pipeline/ingestion/`)

**Goal:** collect candidate articles from public sources.

**Query construction** (`query_builder.py`): builds a deduplicated list of search strings — deliberately lean (NewsAPI's free tier is 100 requests/day):
- 5 top deal keywords × 5 top FMCG keywords, quoted and AND'd: `"acquisition" AND "FMCG"` (25 queries)
- 5 major companies (Nestle, Unilever, PepsiCo, Hindustan Unilever, Dabur) × a 3-keyword disjunction: `"Nestle" AND (acquires OR merger OR funding round)` (5 queries)

**Fetch cascade** (`fetcher.py`, class `ArticleFetcher`), tried in order per query:
1. **NewsAPI** `/v2/everything` — paginated (up to 5 pages × 20 results), 1 request/second self-enforced. A 429 after 3 retries with exponential backoff (`10s, 20s, 40s`) marks NewsAPI **permanently exhausted** for the rest of the run — every remaining query skips straight to GNews.
2. **GNews** `/v4/search` — used once NewsAPI returns 0 results for a query, or is exhausted. Same exhaustion behavior: a 429 marks it exhausted, cascading to RSS for everything remaining.
3. **RSS** — 11 hand-curated trade-press feeds (Livemint, ET Industry/Manufacturing, Just Food, Food Business News M&A/PE/Beverage/Latest, FoodNavigator), always available, no rate limit, no per-article keyword pre-filter (every feed entry proceeds to Phase 3's keyword check with full visibility — an earlier substring pre-filter here was found to silently drop real deals and was removed).

Articles are deduplicated by URL across all three providers as they're collected. `--skip-newsapi` skips straight to RSS-only mode (useful for testing without burning API quota).

**Normalization** (`normalizer.py`): each provider returns a different shape (`FetchedArticle`); this converts them all into one canonical `RawArticle`:
- `article_id` = first 16 hex characters of `SHA-256(url)` — deterministic, so the same article always gets the same ID even fetched by a different provider on a different run.
- `title`/`snippet` are HTML-unescaped (`html.unescape`) and HTML-tag-stripped, so `&#039;`/`&amp;` never leak into downstream output.
- `published_date` is parsed via RFC-822 (RSS) or ISO-8601/`dateutil` fallback into `YYYY-MM-DD`, or `""` if unparseable — never `None`.
- Articles with no title, no URL, or a placeholder title (`[removed]`, `null`) are dropped.

**Output:** `data/raw_articles.json`.

### Phase 2 — Cleaning / de-duplication (`pipeline/cleaning/`)

This is the assignment's "remove duplicates/near-duplicates" requirement. Two layers, cheapest first:

**Layer 1 — exact dedup** (`dedup.py::exact_dedup`): drops an article if its URL was already seen, or if its *normalized* title (lowercased, punctuation stripped) was already seen. O(n) single pass, no scoring involved.

**Layer 2 — near-duplicate clustering** (`dedup.py::find_near_duplicate_clusters`): the same story reported by different outlets rarely shares a URL or exact title, so this catches paraphrased duplicates:
1. Fit a `TfidfVectorizer` (unigrams+bigrams, English stopwords removed) over every surviving article's `title + " " + snippet`.
2. Compute pairwise cosine similarity between every pair of articles (O(n²) — fine at this scale, a typical run has 250-350 articles post-exact-dedup).
3. Any pair with similarity ≥ `SIMILARITY_THRESHOLD` (default **0.85**, configurable) is linked via a Union-Find structure; connected components become clusters.

**Representative selection** (`merger.py::_select_representative`): within a cluster, the article with the **earliest `published_date`** wins (ties broken by highest credibility tier). The rest are attached to it as `related_sources` — not discarded, just folded in, so a reviewer can see who else covered the same story. This `related_sources` count later drives the credibility gate in Phase 4.

**Output:** `data/cleaned_articles.json`, sorted by `published_date` descending.

**Why TF-IDF and not embeddings:** `sentence-transformers` is listed in `requirements.txt` but unused — TF-IDF cosine similarity is cheap, deterministic, needs no model download, and is adequate at the ~300-article scale this pipeline operates at. `SIMILARITY_MODEL=tfidf` is the only implemented option; the config field exists for future extension.

**Known limitation** (see `ASSUMPTIONS.md`): 0.85 is a heuristic threshold, not semantic understanding — it's tuned conservatively to favor keeping distinct stories separate over incorrectly merging two different deals with similar wording.

### Phase 3 — Scoring (`pipeline/scoring/`)

This is the assignment's "filter for relevance" and "check basic credibility" requirements, run in sequence.

**Step A — keyword pre-filter** (`relevance.py::keyword_check`), zero LLM cost: an article passes only if its `title + snippet` matches a deal-keyword regex **and** (an FMCG-keyword regex **or** a known company name from a ~50-company seed list). Both regexes are compiled once at module load. The deal-keyword regex covers verb + gerund + past-tense forms deliberately (`acquir(e|es|ed|ing|sition)`, `invest(s|ing|ed)? in`, `merg(er|ing|ed)`, `rais(e|es|ing|ed) $`, `tak(e|es|ing)|took over`, `bought`, etc.) — an earlier version only matched a subset of these forms and was silently dropping real deals like "...the company is **investing in** rural markets" (only `invests? in` was matched, not the gerund).

**Step B — LLM relevance check** (`relevance.py::LLMRelevanceChecker`): only articles that pass Step A are sent to the LLM — this is the expensive step, gated behind the free Step A filter. One call per article, sequential (not batched, not parallel — kept simple since a typical run only has a handful of Step-A survivors to check). Prompt asks the model to answer `RELEVANT: yes/no` + a one-line reason; temperature 0, max 60 tokens. A malformed or failed response is treated as `fail`, never silently dropped or retried as `pass` — a conservative default. `--mock-llm` substitutes a deterministic stand-in (reuses the Step A signal) so the pipeline is fully testable without API cost.

**Credibility tiering** (`credibility.py::get_credibility_tier`): a static, hand-maintained domain list, not a live reputation score — this directly matches the assignment's ask for "basic credibility," not a research project:

| Tier | Score | Example domains |
|---|---|---|
| 1 (highest) | 3 | reuters.com, bloomberg.com, ft.com, wsj.com, apnews.com, prnewswire.com, businesswire.com |
| 2 | 2 | economictimes.indiatimes.com, livemint.com, forbes.com, cnbc.com, pitchbook.com, foodbusinessnews.net, just-food.com, foodnavigator.com |
| 3 (lowest/unknown) | 1 | every other domain |

Every domain in the tier lists was audited against domains this pipeline's own ingestion actually returns in live runs — not a theoretical list.

**Corroboration gate (new):** every scored deal also carries `source_count` (= 1 + the number of `related_sources` merged into it during cleaning). A Tier-3 deal reported by only one outlet (`source_count == 1`) is included but is never presented as a full newsletter write-up — see Phase 4. This makes "Tier-3 is flagged, not trusted alone" an enforced rule, not just a stated intention.

**Output:** `data/scored_deals.json` + `data/scored_deals.csv` — every article that passed both Step A and Step B, each with `credibility_tier`, `credibility_label`, `relevance_score`, `relevance_reason`, `source_count`.

### Phase 4 — Newsletter generation (`pipeline/newsletter/`)

**Deal value extraction** (`summarizer.py::extract_deal_value`): regex over `title + snippet`, tried in order — `$2.5bn`, `$500m`, `₹500 crore`, `£200m`, bare `2.5bn`/`500m`/`500 million` (assumed USD). Zero LLM cost; empty string if nothing matches, rendered as `"undisclosed"` downstream.

**LLM summary** (`summarizer.py::Summarizer.summarize_one`): one call per relevance-passed deal, temperature 0.2, max 150 tokens. Prompt asks for exactly 2-3 sentences covering who/what/value/why-it-matters, grounded **only** in the title+snippet already on file — not a re-fetch of the full article (see `ASSUMPTIONS.md` for why: keeps the pipeline fast and avoids full-text scraping-rights questions for every source).

**Assembly** (`assembler.py::build_newsletter`):
1. Keep only `relevance_score == "pass"` deals.
2. Split off single-sourced Tier-3 deals (`_is_unconfirmed_low_tier`) — these never compete for the main body, they go straight to Worth Watching regardless of ranking.
3. Sort the remainder: credibility tier descending, then publish date descending, then deal-type as a tiebreaker (acquisition > merger > stake > funding > unknown).
4. Take the top N (default 10, `--top-n`) as full write-ups; anything beyond that, plus every Tier-2 deal that didn't make the cut, plus the single-sourced Tier-3 deals from step 2, become "Worth Watching" — visible, but not a full section.

**Export** (`exporter.py::export_newsletter`) — three formats from the same `NewsletterData`, all written unconditionally (even an empty run produces valid, openable files with a "No Qualifying Deals Found" state):
- **DOCX**: title/period/summary-stats header, one heading + 7-row table (Companies, Deal Type, Value, Date, Source, Credibility, **Corroboration**) + LLM summary + hyperlink per deal, then a Worth Watching bulleted list, color-coded credibility cells (green/yellow/white).
- **XLSX**: "Deals" sheet (13 columns incl. `Sources`), color-coded rows by tier, "Worth Watching" sheet, "Summary" sheet.
- **PPTX**: title slide, one slide per deal, Worth Watching slide.

## 5. API Layer (`api/`)

A thin FastAPI service whose only job is to read `data/*.json` / `newsletter/*` off disk and reshape them into the JSON contract the frontend expects — it does not duplicate any pipeline logic.

| Method | Path | Reads / does |
|---|---|---|
| `GET /api/health` | Uptime + current execution status |
| `GET /api/dashboard` | Aggregated payload for the Dashboard page (KPIs, recent deals, funnel, newsletter metadata) |
| `GET /api/pipeline` | Per-stage funnel counts (raw → cleaned → keyword → llm → scored → newsletter) |
| `GET /api/pipeline/{stage}` | Record-level detail for one stage |
| `GET /api/deals` | All scored deals, shaped for the Deal Intelligence page |
| `GET /api/analytics` | Publisher/deal-type/credibility distributions, timeline, funnel |
| `GET`/`PUT /api/settings` | Read/update an in-memory config overlay (not persisted to `.env`) |
| `POST /api/execution/start` | Spawns `python -m pipeline.run` as a real subprocess (`subprocess.Popen`), 409s if one is already running |
| `GET /api/execution/status` | Poll target — frontend polls this every 2s while a run is in progress |
| `GET /api/logs` | Tail of the subprocess's stdout, parsed into structured entries |
| `GET /api/downloads`, `GET /api/download/{filename}` | List / stream the newsletter and CSV files |

**Why this can't be a Vercel serverless function:** `/api/execution/start` launches a long-lived background subprocess and tracks its state in an in-memory `dict` guarded by a `threading.Lock` (`api/services.py`) — that state has to survive for the 2-5 minutes the pipeline takes to run, and serverless functions don't guarantee the same warm instance serves your next poll request. The API needs a host that runs one persistent process: see `README.md`'s deployment section.

## 6. Frontend Layer (`app/`)

React 19 + TypeScript, built with Vite, styled with Tailwind CSS using a token-based design system (`app/src/styles/tokens.css` — semantic CSS variables, full light/dark pairs, no hardcoded colors anywhere in the component tree).

**Pages** (`app/src/pages/`, routed in `app/src/routes/index.tsx`) — five fixed routes, no nested routing:

| Route | Page | Answers |
|---|---|---|
| `/` | Dashboard | "What happened in the latest run?" — KPIs, funnel, recent deals, newsletter downloads, mini analytics |
| `/pipeline` | Pipeline Explorer | "How did we get this result?" — stage-by-stage funnel, per-article pass/fail, logs |
| `/deals` | Deal Intelligence | The final shortlisted deals only, filterable/sortable/searchable |
| `/analytics` | Analytics | Aggregate charts — source distribution, deal types, credibility, timeline |
| `/settings` | Settings | Pipeline run configuration (days, top N, model, skip-NewsAPI, mock-LLM) |

**State/data**: TanStack Query for all server data (polling `/api/execution/status` every 2s during a run, invalidating dashboard/deals/analytics queries on completion), Zustand for local UI state (theme, execution banner, notifications), `axios` for HTTP. `VITE_USE_MOCKS=true` swaps every API call for an in-memory fixture (`app/src/mocks/data.ts`) so the UI is fully developable without a running backend.

**Charts**: Recharts for line/area (Publication Timeline); everything else (distribution bars, credibility stacked bar, pipeline funnel) is hand-rolled CSS — deliberately, both because the design spec forbids pie/gauge/3D charts and because Recharts' `<Bar>` had a real React-19 rendering incompatibility that was worked around by switching to CSS bars.

## 7. Data Schemas

### `RawArticle` (Phase 1 output)
```python
article_id: str        # sha256(url)[:16]
title: str              # never empty, HTML-unescaped
url: str                 # never empty
source: str               # publisher name, e.g. "Reuters"
source_domain: str         # bare domain, e.g. "reuters.com"
published_date: str         # "YYYY-MM-DD" or ""
snippet: str                # HTML-stripped + unescaped, never null
fetched_at: str               # ISO-8601 timestamp
```

### `CleanedArticle` (Phase 2 output) — adds:
```python
related_sources: list[dict]  # other outlets reporting the same story (empty if none merged)
```

### `ScoredDeal` (Phase 3 output) — adds:
```python
companies: list[str]        # FMCG company names detected via regex, max 3
deal_type: str                # "acquisition" | "merger" | "stake" | "funding round" | "invests in" | "unknown"
deal_value: str                 # "" until Phase 4 fills it in via regex
credibility_tier: int             # 3 (tier1, highest) | 2 (tier2) | 1 (tier3/unknown, lowest)
credibility_label: str              # "tier1" | "tier2" | "tier3"
relevance_score: str                  # "pass" | "fail"
relevance_reason: str                   # LLM's one-line reason
summary: str                              # "" until Phase 4 fills it in
source_count: int                           # 1 + len(related_sources); gates the Tier-3 single-source rule
```

### `NewsletterData` (Phase 4 output, in-memory only — not written to disk as JSON)
```python
deal_sections: list[DealSection]   # full write-ups, top-N, single-source Tier-3 excluded
worth_watching: list[WorthWatchingItem]  # overflow Tier-1/2 + all single-source Tier-3 deals
tier1_count / tier2_count / tier3_count: int  # counted over ALL relevance-passed deals, not just deal_sections
```

## 8. Configuration (`pipeline/utils/config.py`)

Everything is a `PipelineConfig` dataclass field, populated from environment variables (`.env`, loaded via `python-dotenv`) with CLI flags as the final override. No config is hardcoded elsewhere in the pipeline.

| Env var | CLI flag | Default | Notes |
|---|---|---|---|
| `NEWS_API_KEY` | — | *(required)* | |
| `GNEWS_API_KEY` | — | *(optional)* | RSS-only fallback used if absent |
| `LLM_API_KEY` | — | *(required)* | Any OpenAI-compatible endpoint |
| `LLM_MODEL` | — | `gpt-4o-mini` | |
| `LLM_API_BASE_URL` | — | `https://api.openai.com/v1` | |
| `DEFAULT_DAYS` | `--days` | `7` | Lookback window |
| `DEFAULT_TOP_N` | `--top-n` | `10` | Deals in the newsletter main body |
| `SIMILARITY_THRESHOLD` | — | `0.85` | Near-duplicate cosine threshold |
| `OUTPUT_DIR` / `NEWSLETTER_DIR` | `--output` | `./data` / `./newsletter` | |
| `LOG_LEVEL` / `LOG_FORMAT` | — | `INFO` / `text` | `text` or `json` |
| — | `--skip-newsapi` | off | RSS-only mode |
| — | `--mock-llm` | off | No real LLM calls — for testing |

`PipelineConfig.validate()` is called once at startup and returns a list of errors (missing keys, out-of-range threshold, `days < 1`) rather than raising — `main()` logs each and exits 1 without partial output.

## 9. Design Decisions & Trade-offs

- **Rule-based first, LLM only where necessary.** Keyword regex does the cheap 90% of filtering; the LLM is only asked to adjudicate the articles that already look plausible. This is what keeps a typical run to single-digit-dollars of API cost.
- **Sequential LLM calls, not batched/parallel.** Simpler failure handling (one bad response doesn't need to be un-mixed from a batch), and at this pipeline's scale (a handful of Step-A survivors per run) the latency cost of sequential calls is a few seconds, not a bottleneck worth the complexity of concurrency.
- **Flat files, not a database.** Each phase writes one JSON file the next phase reads. No ORM, no migrations, no connection pooling — appropriate for a single-run, single-user demo pipeline; the trade-off is explicitly called out in `ASSUMPTIONS.md` (no dedup across separate runs, no run history).
- **Credibility is a static list, not a live score.** Matches the assignment's literal ask ("basic credibility"); a dynamic reputation model would be solving a different, harder problem than what was asked.
- **The API layer never re-implements pipeline logic.** It only reads what the pipeline already wrote. If the scoring logic changes, the API's output changes automatically on the next read — there's exactly one place credibility/relevance/dedup logic lives.

## 10. Running It

See `README.md` for full setup and run instructions (pipeline-only, and full pipeline + API + frontend). Short version:

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in NEWS_API_KEY, GNEWS_API_KEY, LLM_API_KEY
python pipeline/run.py --days 7 --top-n 10
```

## 11. Testing

`tests/` (pytest) covers `pipeline/` logic directly — no API or browser tests. Organized by phase: `test_ingestion.py`, `test_cleaning.py`, `test_scoring.py`, `test_newsletter.py`. Notable coverage: the exact/near-duplicate dedup boundary conditions, the keyword regex's positive/negative cases, the single-source Tier-3 exclusion gate (`test_single_source_tier3_excluded_from_main_body`), and a regression test guarding against `source_count` (or any other `ScoredDeal` field) being silently dropped when `Summarizer.summarize_one()` reconstructs the dataclass (`test_summarize_one_preserves_source_count` — this exact bug happened once during development and is now pinned).

```bash
python -m pytest tests/ -q
```
