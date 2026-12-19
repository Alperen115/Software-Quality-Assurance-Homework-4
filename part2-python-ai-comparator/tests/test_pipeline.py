import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

import config
from analytics.ai_analyzer import analyze_with_ai, validate, consistency_check
from analytics.data_processor import load_and_clean, parse_price
from scrapers.base_scraper import parse_results, extract_int, extract_float


def test_parse_price_formats():
    assert parse_price("42.999,90 TL") == 42999.90
    assert parse_price("36.499₺") == 36499.0
    assert parse_price("42999.50") == 42999.50
    assert parse_price("54,999.00") == 54999.0
    assert np.isnan(parse_price("Fiyat sorunuz"))


def test_mock_cleaning_rules():
    df, stats, meta = load_and_clean(config.MOCK_JSON)
    assert meta["raw_count"] == 15
    assert meta["dropped_duplicates"] == 1 and meta["dropped_invalid_price"] == 1
    assert len(df) == 13 and len(df) >= 10
    assert df["rating"].isna().sum() == 3                      # eksik puan NaN, 0 değil
    assert (df["rating"].dropna() > 0).all()
    assert str(df["review_count"].dtype) == "Int64"
    assert stats["cheapest"]["price"] == df["price_numeric"].min()
    assert stats["highest_rated"]["rating"] == df["rating"].max()


def test_local_fallback_is_valid_and_consistent():
    df, stats, _ = load_and_clean(config.MOCK_JSON)
    res = analyze_with_ai(df, stats, "Gaming Laptop", force_local=True)
    validate(res)
    assert consistency_check(res, stats) == []
    assert "YEREL" in res["source"]


HTML = """<html><body>
<ul>
 <li class="card"><a href="/u/1"><h3 class="t">Laptop A</h3></a><span class="p">42.999,00 TL</span><span class="r">4,7</span><span class="c">(148)</span></li>
 <li class="card"><a href="/u/2"><h3 class="t">Laptop B</h3></a><span class="p">36.499 TL</span></li>
</ul></body></html>"""


def test_parse_with_selectors_keeps_products_without_rating():
    sel = {"card": ".card", "name": ".t", "price": ".p", "rating": ".r", "review": ".c", "link": "a"}
    items = parse_results(HTML, "https://x.com/", "X", sel, 5)
    assert len(items) == 2
    assert items[0]["rating"] == 4.7 and items[0]["review_count"] == 148
    assert items[1]["rating"] is None and items[1]["review_count"] is None
    assert items[1]["product_url"] == "https://x.com/u/2"


def test_generic_fallback_when_selectors_fail():
    items = parse_results(HTML, "https://x.com/", "X", {"card": ".yok", "name": ".yok", "price": ".yok"}, 5)
    assert len(items) == 2 and items[0]["product_name"] == "Laptop A"


def test_extractors():
    assert extract_int("(1.248 yorum)") == 1248
    assert extract_float("4,7") == 4.7 and extract_float("%94") == 4.7 and extract_float(None) is None
