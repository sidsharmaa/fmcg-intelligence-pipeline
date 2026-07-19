"""Ingestion stage — fetch and normalize raw articles from news sources.

Modules:
  - query_builder : builds deduplicated search query strings from config keywords
  - fetcher      : executes queries against NewsAPI (primary) + RSS feeds (fallback)
  - normalizer   : maps heterogeneous API responses onto the RawArticle schema

Usage:
  >>> from pipeline.ingestion.query_builder import build_queries
  >>> from pipeline.ingestion.fetcher import ArticleFetcher
  >>> from pipeline.ingestion.normalizer import ArticleNormalizer
  >>> from pipeline.utils.config import PipelineConfig
  >>> config = PipelineConfig()
  >>> queries = build_queries(config)
  >>> articles = ArticleFetcher().ingest(queries, config.default_days)
  >>> raw = ArticleNormalizer().normalize_many(articles)
"""
