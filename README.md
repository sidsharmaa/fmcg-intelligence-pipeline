# FMCG Deal Intelligence Newsletter Agent

An agent that scans public news sources for recent FMCG (Fast-Moving Consumer Goods) M&A and investment activity, removes duplicate/near-duplicate coverage, filters for genuine relevance, checks basic source credibility, and produces a short, skimmable newsletter — plus the raw data behind it.

**Demo app:** https://fmcg-intelligence-pipeline.vercel.app
**Source code:** https://github.com/sidsharmaa/fmcg-intelligence-pipeline

---

## 1. What this repo delivers, against the brief

| Assignment ask | Where it's satisfied |
|---|---|
| Aggregate deal-related news on FMCG | `pipeline/ingestion/` — NewsAPI → GNews → 11 RSS feeds cascade, ~40 targeted search queries. See §5. |
| Remove duplicates/near-duplicates | `pipeline/cleaning/` — exact match + TF-IDF cosine-similarity clustering. See §6. |
| Filter for relevance to FMCG deals | `pipeline/scoring/relevance.py` — keyword pre-filter + LLM confirmation. See §6. |
| Check basic credibility of sources | `pipeline/scoring/credibility.py` — static 3-tier domain list. See §7. |
| Output a short, structured newsletter draft | `pipeline/newsletter/` — DOCX/XLSX/PPTX export. See §8. |
| Demo app (Vercel/Streamlit) | `app/` (React) + `api/` (FastAPI), deployed — see §10. |
| GitHub repo + architecture diagram + README | This repo; diagram and full component-level detail in [`architecture.md`](./architecture.md). |
| Raw data in CSV/JSON | [`data/`](./data) — committed to this repo (see §9). |
| Pipeline explanation (dedup + relevance briefly explained) | §6 below, and in more depth in [`PIPELINE.md`](./PIPELINE.md) and [`architecture.md`](./architecture.md). |
| Newsletter in excel/word/ppt | [`newsletter/`](./newsletter) — committed to this repo (see §9). |

---

## 2. What it does, in one pass

```
NewsAPI / GNews / RSS  →  Ingest  →  Clean (de-dup)  →  Score (relevance + credibility)  →  Newsletter (DOCX/XLSX/PPTX)
```

Four stages, run in order, each a plain Python module that reads the previous stage's JSON output and writes its own. No database, no message queue, no scheduler — a deliberately minimal shape for a demo-scoped agent. Rule-based checks run first and are free; the LLM is only called on articles that already look plausible (relevance confirmation) or that made the final cut (summary writing), which keeps a typical run's LLM cost low and its behavior predictable.

Full architectural detail — every module, every data schema, every design trade-off — is in [`architecture.md`](./architecture.md). This README stays at the "what and why" level; that document is the "how, precisely."

## 3. Try it

**Live demo:** https://fmcg-intelligence-pipeline.vercel.app — click "Run Pipeline" to trigger a real run, or browse the most recent run's results (Dashboard, Pipeline Explorer, Deal Intelligence, Analytics).

**Run it yourself** — see §11.

## 4. High-level architecture

```mermaid
flowchart LR
    A["NewsAPI / GNews\n/ 11 RSS feeds"] --> B["Ingest\npipeline/ingestion/"]
    B --> C["Clean\nde-dup / near-dup\npipeline/cleaning/"]
    C --> D["Score\nrelevance + credibility\npipeline/scoring/"]
    D --> E["Newsletter\nsummarize + export\npipeline/newsletter/"]
    E --> F["DOCX / XLSX / PPTX"]
    D -.-> G["scored_deals.json/.csv"]
    B -.-> H["raw_articles.json"]
    C -.-> I["cleaned_articles.json"]
```

The pipeline (`pipeline/`) is fully standalone — `python pipeline/run.py` works with no other service running. On top of it, `api/` (FastAPI) reads the pipeline's output files and serves them to `app/` (a React dashboard), so the pipeline can be triggered and its results explored from a browser instead of a terminal. See [`architecture.md`](./architecture.md) for the full diagram including the API and frontend layers, every module's responsibility, and every data schema.

## 5. Ingestion — how articles are aggregated

- **Sources, tried in order per query:** NewsAPI (`/v2/everything`, primary) → GNews (`/v4/search`, fallback once NewsAPI is rate-limited or exhausted) → 11 RSS feeds (Livemint, ET Industry/Manufacturing FMCG feeds, Just Food, Food Business News M&A/PE/Beverage/Latest, FoodNavigator — always available, no rate limit).
- **What's searched:** ~40 queries combining deal-type keywords (`acquisition`, `merger`, `funding round`, `invests in`, `stake`, ...) with FMCG-sector keywords (`FMCG`, `consumer goods`, `beverage`, `personal care`, `packaged food`, ...) and a curated list of ~50 known FMCG companies (Nestlé, Unilever, PepsiCo, Hindustan Unilever, Dabur, Marico, and more — see `pipeline/utils/config.py`).
- **Window:** rolling lookback (default 7 days, `--days N`), not a fixed calendar period — every run re-queries live, there is no cached/stale dataset.
- **Output:** `data/raw_articles.json`.

## 6. De-duplication and relevance — briefly explained

**De-duplication** (`pipeline/cleaning/`), two layers:
1. **Exact** — same URL, or same title after lowercasing and stripping punctuation, is dropped outright.
2. **Near-duplicate** — different outlets often re-report the same deal in different words. TF-IDF vectorizes each surviving article's title+snippet, cosine similarity is computed pairwise, and anything ≥ 0.85 similarity is clustered together (Union-Find). One representative per cluster (earliest published, highest-credibility tiebreak) survives into the newsletter; the rest are kept as `related_sources` on that representative, not thrown away — so a reviewer can see who else covered the same story, and so the newsletter can later distinguish a deal reported by one obscure blog from one confirmed by three outlets.

**Relevance filtering** (`pipeline/scoring/relevance.py`), two layers:
1. **Keyword pre-filter** — free, instant. An article must match a deal-type keyword *and* (an FMCG-sector keyword *or* a known company name) to proceed. This eliminates the bulk of irrelevant news (sports, politics, unrelated business stories) before any paid API call.
2. **LLM confirmation** — only articles that pass the keyword filter are sent to the LLM, one call each, asked a direct yes/no ("is this actually about a completed or announced FMCG deal?") with a one-line reason. This catches what keyword matching alone can't: a headline that happens to contain "acquisition" and "beverage" but isn't actually reporting a deal (e.g. a stock analyst note, an unrelated mention).

Both steps are logged with their pass/fail counts (visible in `stdout` and in the Pipeline Explorer page of the demo app), so the funnel — how many articles survived each stage and why — is fully traceable, not a black box.

## 7. Credibility — briefly explained

A static, three-tier domain lookup — deliberately simple, matching the brief's ask for "basic" credibility rather than a live reputation model:

| Tier | Example domains |
|---|---|
| **1 (highest)** | reuters.com, bloomberg.com, ft.com, wsj.com, apnews.com, prnewswire.com, businesswire.com |
| **2** | economictimes.indiatimes.com, livemint.com, forbes.com, cnbc.com, pitchbook.com, foodbusinessnews.net, just-food.com, foodnavigator.com |
| **3 (lowest/unknown)** | every other domain |

Tier 3 sources are **included, not discarded** — but a Tier-3 deal reported by only a single outlet (no corroborating source found during de-duplication) is never presented as a full newsletter write-up; it's demoted to a "Worth Watching" note instead. A Tier-3 deal that a second outlet also picked up is treated normally. This rule is enforced in code (`pipeline/newsletter/assembler.py::_is_unconfirmed_low_tier`) and covered by tests, not just stated as an intention.

## 8. The newsletter

Assembled from the top-N (default 10, `--top-n`) relevance-passed, credibility-tiered deals, sorted highest-credibility-and-most-recent first. Each entry: headline, companies involved, deal type, disclosed value (extracted via regex, or "undisclosed"), publish date, source + credibility tier, corroboration count, and a 2-3 sentence LLM-drafted summary (who/what/value/why it matters) with a link to the original article. Deals that didn't make the top N, plus flagged single-source Tier-3 stories, appear in a short "Worth Watching" section instead of being silently dropped.

Exported to three formats from the same underlying data — [`newsletter/fmcg_deals_newsletter.docx`](./newsletter/fmcg_deals_newsletter.docx), [`.xlsx`](./newsletter/fmcg_deals_newsletter.xlsx), [`.pptx`](./newsletter/fmcg_deals_newsletter.pptx) — so it's usable directly as an email attachment, a data sheet, or a slide deck, and readable end-to-end by a business user in under a minute.

## 9. Deliverables in this repo

| Deliverable | Location |
|---|---|
| Raw articles (pre-cleaning) | [`data/raw_articles.json`](./data/raw_articles.json) |
| Cleaned articles (post de-dup) | [`data/cleaned_articles.json`](./data/cleaned_articles.json) |
| Scored deals (relevance + credibility) | [`data/scored_deals.json`](./data/scored_deals.json) / [`.csv`](./data/scored_deals.csv) |
| Newsletter | [`newsletter/fmcg_deals_newsletter.docx`](./newsletter/fmcg_deals_newsletter.docx), [`.xlsx`](./newsletter/fmcg_deals_newsletter.xlsx), [`.pptx`](./newsletter/fmcg_deals_newsletter.pptx) |
| Pipeline + credibility/de-dup logic explained | [`PIPELINE.md`](./PIPELINE.md) |
| Assumptions & known limitations | [`ASSUMPTIONS.md`](./ASSUMPTIONS.md) |
| Full architecture (every module, schema, trade-off) | [`architecture.md`](./architecture.md) |

These files are committed as-is (not gitignored) precisely because they're graded deliverables, not build artifacts — re-running the pipeline overwrites them with a fresh run.

## 10. Deployment

- **Frontend** (`app/`) — deployed to **Vercel**: https://fmcg-intelligence-pipeline.vercel.app. `VITE_API_BASE_URL` is set at build time (Vercel project env var) to the deployed backend's URL.
- **Backend** (`api/`) — deployed to **Render**: https://fmcg-deal-intelligence-api.onrender.com. A persistent web service (not serverless — it spawns the pipeline as a long-lived subprocess and tracks its state in memory, which needs one continuously-running process; see [`architecture.md`](./architecture.md#5-api-layer-api) for why). Same `.env` keys as local (`NEWS_API_KEY`, `GNEWS_API_KEY`, `LLM_API_KEY`) plus `ALLOWED_ORIGINS` (set to the Vercel URL above, for CORS) are set as Render environment variables.
- Exact deploy configs: [`vercel.json`](./app/vercel.json) (frontend) and [`render.yaml`](./render.yaml) (backend).
- **A live "Run Pipeline" button on a public demo link spends real API quota on every click** — the backend enforces a cooldown between runs (see `api/services.py`) specifically to bound that exposure; it is not unlimited.

## 11. Running it yourself

### Prerequisites
- Python 3.11+
- Node.js 20+ (only if running the frontend)
- API keys: [NewsAPI](https://newsapi.org) (free tier), [GNews](https://gnews.io) (free tier, optional — RSS covers ingestion if omitted), and any OpenAI-compatible LLM API key.

### Pipeline only (CLI) — the core deliverable, no frontend needed

```bash
python -m venv venv && venv\Scripts\activate     # Windows
# source venv/bin/activate                        # macOS / Linux

pip install -r requirements.txt
cp .env.example .env    # fill in NEWS_API_KEY, GNEWS_API_KEY, LLM_API_KEY

python pipeline/run.py --days 7 --top-n 10
```

Produces `data/raw_articles.json`, `data/cleaned_articles.json`, `data/scored_deals.json`/`.csv`, and `newsletter/fmcg_deals_newsletter.{docx,xlsx,pptx}`.

**Useful flags:** `--skip-newsapi` (RSS-only, avoids NewsAPI's 100-req/day free-tier cap while testing), `--mock-llm` (no real LLM calls — deterministic placeholder text, for testing the pipeline shape without API cost), `--output DIR` (override the output directory).

### Full demo app (API + frontend), locally

```bash
# terminal 1 — backend
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000

# terminal 2 — frontend
cd app
npm install
cp .env.example .env    # VITE_API_BASE_URL=http://127.0.0.1:8000, VITE_USE_MOCKS=false
npm run dev
```

Open `http://localhost:5173`.

### Tests

```bash
python -m pytest tests/ -q
```

## 12. Tech stack

- **Pipeline:** Python 3.12 — `requests`/`feedparser` for ingestion, `scikit-learn` (TF-IDF) for de-duplication, `openai` SDK (works with any OpenAI-compatible endpoint) for relevance/summarization, `python-docx`/`openpyxl`/`python-pptx` for export.
- **API:** FastAPI + Pydantic.
- **Frontend:** React 19 + TypeScript + Vite, Tailwind CSS, TanStack Query, Zustand, Recharts.
- **Data sources:** public news search only (NewsAPI, GNews, RSS) — no paid/licensed feeds.

## 13. Repo structure

```
pipeline/       ingestion, cleaning, scoring, newsletter generation — the core deliverable
api/            FastAPI service exposing pipeline outputs to the frontend
app/            React + Vite demo frontend
data/           raw/cleaned/scored data — CSV/JSON deliverable
newsletter/     generated newsletter — docx/xlsx/pptx deliverable
tests/          pytest suite
README.md       this file
architecture.md full system architecture, module-by-module
PIPELINE.md     de-dup / relevance / credibility logic, assignment-facing summary
ASSUMPTIONS.md  explicit scope decisions and known limitations
```
