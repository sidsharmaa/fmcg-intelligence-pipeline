# pipeline/utils/logger.py
from __future__ import annotations

import logging
import sys
from typing import Literal

from .config import PipelineConfig


def setup_logger(
    name: str,
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO",
    fmt: Literal["text", "json"] = "text",
) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    if logger.handlers:
        return logger

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(getattr(logging, level.upper()))
    handler.stream.reconfigure(
        encoding="utf-8"
    )  # prevent cp1252 Unicode crashes on Windows

    if fmt == "json":
        formatter = logging.Formatter(
            '{"time":"%(asctime)s","name":"%(name)s","level":"%(levelname)s","msg":"%(message)s"}'
        )
    else:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%H:%M:%S",
        )

    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


def get_logger(name: str, config: PipelineConfig | None = None) -> logging.Logger:
    if config is None:
        return setup_logger(name)
    return setup_logger(name, level=config.log_level, fmt=config.log_format)
