"""Cleaning stage — de-duplication and normalization of raw articles.

Modules:
  - dedup : exact dedup (URL + normalized title) + near-duplicate TF-IDF clustering
  - merger : cluster representative selection + CleanedArticle output

Usage:
  >>> from pipeline.cleaning.dedup import exact_dedup, find_near_duplicate_clusters
  >>> from pipeline.cleaning.merger import clean_articles, cleaned_to_dict_list
  >>> from pipeline.utils.config import PipelineConfig
  >>> config = PipelineConfig()
  >>> cleaned = clean_articles(raw_articles, config)
"""
