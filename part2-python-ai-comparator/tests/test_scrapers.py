"""Scraper katmanı testleri (Ahmet'in BS4/lxml ayrıştırıcısı + runner + main entegrasyonu). İnternet gerekmez."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
import main as app
from scrapers import runner
from scrapers.base_scraper import extract_float, extract_int, parse_results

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
    assert items[1]["rating"] is None and items[1]["review_count"] is None   # eksik alan -> None, ürün atlanmaz
    assert items[1]["product_url"] == "https://x.com/u/2"                    # tam URL


def test_generic_fallback_when_selectors_fail():
    items = parse_results(HTML, "https://x.com/", "X", {"card": ".yok", "name": ".yok", "price": ".yok"}, 5)
    assert len(items) == 2 and items[0]["product_name"] == "Laptop A"


def test_extractors():
    assert extract_int("(1.248 yorum)") == 1248
    assert extract_float("4,7") == 4.7 and extract_float("%94") == 4.7 and extract_float(None) is None


class _Fake:
    def __init__(self, name, n, fail=False):
        self.SITE_NAME, self.n, self.fail, self.screenshot_path = name, n, fail, f"screenshots/{name}.png"

    def run(self, keyword, limit=None):
        if self.fail:
            raise RuntimeError("CAPTCHA")
        n = self.n if limit is None else min(self.n, limit)
        return [{"source_site": self.SITE_NAME, "product_name": f"{self.SITE_NAME} {i}", "price_raw": "10.000 TL",
                 "rating": None, "review_count": None, "product_url": f"https://{self.SITE_NAME}.com/{i}"}
                for i in range(n)]


def _patch(monkeypatch, sites, backup):
    for attr, obj in zip(("Site1Scraper", "Site2Scraper", "Site3Scraper"), sites):
        monkeypatch.setattr(runner, attr, lambda headless, o=obj: o)
    monkeypatch.setattr(runner, "BackupScraper", lambda headless: backup)


def test_runner_survives_one_failing_site_and_uses_backup(monkeypatch, tmp_path):
    _patch(monkeypatch, [_Fake("A", 5), _Fake("B", 5, fail=True), _Fake("C", 5)], _Fake("D", 5))
    out = runner.collect_products("Gaming Laptop", output_json=tmp_path / "raw.json")
    data = json.loads(out.read_text(encoding="utf-8"))
    assert len(data["products"]) >= config.MIN_TOTAL_PRODUCTS
    assert data["sites_searched"] == ["A", "C", "D"] and data["search_keyword"] == "Gaming Laptop"
    assert set(data["products"][0]) == {"source_site", "product_name", "price_raw", "rating", "review_count", "product_url"}


def test_runner_output_is_consumable_by_pandas_stage(monkeypatch, tmp_path):
    from analytics.data_processor import load_and_process_products
    _patch(monkeypatch, [_Fake("A", 5), _Fake("B", 5), _Fake("C", 5)], _Fake("D", 5))
    out = runner.collect_products("Gaming Laptop", output_json=tmp_path / "raw.json")
    ds = load_and_process_products(out, export_csv=False)
    assert ds.stats["valid_product_count"] == 15


def test_keyword_validation():
    assert app.read_keyword("Gaming Laptop") == "Gaming Laptop"
    assert app.read_keyword("a") is None and app.read_keyword("   ") is None and app.read_keyword("x<script>") is None


def test_main_falls_back_when_openai_unavailable(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(app, "BASE_DIR", tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "mock_products.json").write_text((config.MOCK_JSON).read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["main.py", "--query", "Gaming Laptop", "--use-mock", "--no-pdf"])
    monkeypatch.setattr("analytics.ai_analyzer.load_dotenv", lambda *a, **k: None, raising=False)
    assert app.main() == 0
    out = capsys.readouterr().out
    assert "Offline" in out or "offline" in out
    assert (tmp_path / "output" / "comparison_report.html").exists()


class _Named:
    def __init__(self, site, names):
        self.SITE_NAME, self.names, self.screenshot_path = site, names, f"screenshots/{site}.png"

    def run(self, keyword, limit=None):
        return [{"source_site": self.SITE_NAME, "product_name": n, "price_raw": "50.000 TL", "rating": None,
                 "review_count": None, "product_url": f"https://{self.SITE_NAME}.com/{i}"}
                for i, n in enumerate(self.names[:limit])]


def test_runner_applies_gaming_rule_on_combined_list(monkeypatch, tmp_path):
    """Az gaming ürünlü site (Teknosa gibi) yüzünden oyun kuralı devre dışı kalmamalı."""
    a = _Named("A", [f"Asus TUF Gaming F{i} RTX4060" for i in range(5)])
    b = _Named("B", [f"MSI Katana Gaming {i} RTX4050" for i in range(5)])
    c = _Named("C", ["Acer Aspire Lite N4500 4GB", "Apple Pencil USB-C Kalem", "Acer Nitro Lite RTX3050"])
    _patch(monkeypatch, [a, b, c], _Fake("D", 5))
    out = runner.collect_products("Gaming Laptop", output_json=tmp_path / "raw.json")
    names = [p["product_name"] for p in json.loads(out.read_text(encoding="utf-8"))["products"]]
    assert len(names) == 11 and "Acer Nitro Lite RTX3050" in names
    assert not any("Aspire" in n or "Pencil" in n for n in names)
