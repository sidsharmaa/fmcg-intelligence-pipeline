# pipeline/cleaning/dedup.py
"""Two-layer de-duplication: exact match + near-duplicate TF-IDF clustering.

Layer 1 — Exact dedup:
  - Same URL → drop
  - Same normalized title → drop

Layer 2 — Near-duplicate:
  - TF-IDF cosine similarity on title + snippet
  - Threshold: 0.85 (configurable)
  - Union-Find clustering to group similar articles
"""

from __future__ import annotations

import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from pipeline.ingestion.normalizer import RawArticle
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# ── Helpers ────────────────────────────────────────────────────────────────────

_NONALNUM = re.compile(r"[^a-z0-9\s]")


def _normalize_title(title: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    return _NONALNUM.sub("", title.lower())


# ── Union-Find ─────────────────────────────────────────────────────────────────


class _UnionFind:
    """Lightweight Union-Find with path compression and union by rank."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]  # compress path
            x = self.parent[x]
        return x

    def union(self, x: int, y: int) -> None:
        px, py = self.find(x), self.find(y)
        if px == py:
            return
        if self.rank[px] < self.rank[py]:
            px, py = py, px
        self.parent[py] = px
        if self.rank[px] == self.rank[py]:
            self.rank[px] += 1


# ── Exact deduplication ────────────────────────────────────────────────────────


def exact_dedup(articles: list[RawArticle]) -> list[RawArticle]:
    """
    Remove articles that are exact duplicates by URL or normalized title.
    Preserves insertion order.
    """
    seen_urls: set[str] = set()
    seen_norm_titles: set[str] = set()
    result: list[RawArticle] = []

    for article in articles:
        url = article.url.strip()
        norm_title = _normalize_title(article.title)

        if url in seen_urls:
            logger.debug(f"Dropping (duplicate URL): {article.title[:60]}")
            continue
        if norm_title in seen_norm_titles:
            logger.debug(f"Dropping (duplicate title): {article.title[:60]}")
            continue

        seen_urls.add(url)
        seen_norm_titles.add(norm_title)
        result.append(article)

    dropped = len(articles) - len(result)
    if dropped:
        logger.info(
            f"Exact dedup: {dropped} duplicates removed ({len(result)} survive)"
        )
    else:
        logger.info("Exact dedup: no duplicates found")

    return result


# ── Near-duplicate detection ──────────────────────────────────────────────────


def find_near_duplicate_clusters(
    articles: list[RawArticle],
    threshold: float = 0.85,
) -> list[list[int]]:
    """
    Find clusters of near-duplicate articles using TF-IDF cosine similarity.

    Returns a list of clusters, each cluster being a list of article indices.
    Singletons are included for articles with no near-duplicates.
    """
    if not articles:
        return []

    # Build text corpus: title + " " + snippet
    texts = [f"{a.title} {a.snippet}" for a in articles]

    # TF-IDF vectorization
    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        stop_words="english",
        lowercase=True,
    )
    tfidf_matrix = vectorizer.fit_transform(texts)

    n = len(articles)
    uf = _UnionFind(n)

    # Pairwise similarity — O(n²) but n is small (Phase 2 output ≈ 77 articles)
    for i in range(n):
        for j in range(i + 1, n):
            sim = cosine_similarity(tfidf_matrix[i], tfidf_matrix[j])[0, 0]
            if sim >= threshold:
                uf.union(i, j)

    # Collect clusters
    root_to_indices: dict[int, list[int]] = {}
    for i in range(n):
        root = uf.find(i)
        root_to_indices.setdefault(root, []).append(i)

    clusters = list(root_to_indices.values())

    non_singletons = [c for c in clusters if len(c) > 1]
    logger.info(
        f"Near-duplicate clusters: {len(non_singletons)} multi-article clusters "
        f"({sum(len(c) for c in non_singletons)} articles affected), "
        f"{len([c for c in clusters if len(c) == 1])} singletons"
    )

    return clusters
