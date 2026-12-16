"""
Stage 1 Interface Stub — Web Search & Extraction Runner (Ahmet's Integration Point).

Ahmet implements the 3 e-commerce Selenium + BeautifulSoup/lxml scrapers inside
`scrapers/` and exposes `collect_products(keyword: str) -> Path` writing to
`data/raw_products.json` following the shared JSON contract documented in
`data/mock_products.json`.
"""

from __future__ import annotations

from pathlib import Path


def collect_products(keyword: str, output_json: str | Path = "data/raw_products.json") -> Path:
    """
    Searches at least 3 e-commerce websites for `keyword`, extracts >= 10 products
    using Selenium + BeautifulSoup/lxml, captures automation screenshots, and writes
    the results to `output_json`.
    """
    raise NotImplementedError(
        "Ahmet's scraping pipeline (`scrapers/runner.py`) is not connected yet. "
        "Run with `--use-mock` to test Stage 2 (Pandas + ChatGPT + HTML/PDF Report) "
        "using `data/mock_products.json`."
    )
