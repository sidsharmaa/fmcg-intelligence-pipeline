# pipeline/newsletter/__init__.py
"""Newsletter generation stage.

Modules:
  - summarizer : LLM summary generation + deal value extraction
  - assembler  : build newsletter structure (header, deal sections, worth-watching)
  - exporter   : export to docx / xlsx / pptx

Usage:
  >>> from pipeline.newsletter.summarizer import summarize_deals
  >>> from pipeline.newsletter.assembler import build_newsletter
  >>> from pipeline.newsletter.exporter import export_newsletter
  >>> scored = []   # ScoredDeal list from Phase 4
  >>> summarized = summarize_deals(scored, config)
  >>> newsletter = build_newsletter(summarized, config)
  >>> export_newsletter(newsletter, config.newsletter_dir)
"""

from __future__ import annotations
