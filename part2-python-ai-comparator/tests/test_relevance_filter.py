"""Alaka filtresi testleri (internet gerekmez)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scrapers.relevance_filter import clean_url, filter_products

KW = "Gaming Laptop"


def P(name, price="50.000 TL", url="https://x.com/urun/1", rating=None):
    return {"source_site": "X", "product_name": name, "price_raw": price, "rating": rating,
            "review_count": None, "product_url": url}


def names(res):
    return [p["product_name"] for p in res]


def test_removes_accessories_and_other_categories():
    items = [P("Coolcold AL5048 Gaming Laptop Soğutucu", "239,95 TL"), P("Philips Buharlı Ütü", "6.999,00 TL"),
             P("Xiaomi 18 Pro Max Akıllı Telefon", "139.999,00 TL"), P("Asus TUF Gaming F16 RTX5060")]
    assert names(filter_products(items, KW)) == ["Asus TUF Gaming F16 RTX5060"]


def test_listing_page_with_keyword_as_name_is_removed():
    assert filter_products([P("Gaming Laptop", "215,95 TL")], KW) == []
    assert filter_products([P("MSI Katana Gaming", url="https://x.com/arama?q=laptop")], KW) == []


def test_real_laptops_with_standart_or_kablosuz_are_kept():
    items = [P("Lenovo LOQ 15 Standart Garantili RTX4050"), P("MSI Katana 15 Kablosuz Wi-Fi 6E Gaming Laptop"),
             P("Monster Abra A5 Tablet Modlu Gaming Laptop")]
    assert len(filter_products(items, KW)) == 3


def test_standalone_stand_and_cable_still_removed():
    assert filter_products([P("Laptop Stand Alüminyum Gaming")], KW) == []
    assert filter_products([P("HDMI Kablo 2m Gaming Laptop İçin")], KW) == []


def test_non_gaming_laptops_dropped_when_enough_gaming_ones():
    gaming = [P(f"Asus TUF Gaming F{i} RTX4060", f"{60000 + i * 1000}") for i in range(6)]
    plain = [P("Acer Aspire Lite N4500 4GB 128 SSD", "17.999,00 TL")]
    res = filter_products(gaming + plain, KW)
    assert len(res) == 6 and all("Aspire" not in n for n in names(res))


def test_gaming_rule_skipped_if_it_would_leave_too_few():
    items = [P("Lenovo LOQ 15IRX9 i5 16GB", "45.000 TL"), P("HP Victus 15 i5 16GB", "42.000 TL"),
             P("Asus TUF Gaming F16 RTX4060", "62.000 TL")]
    assert len(filter_products(items, KW)) == 3        # sadece 1 ürün kalacaktı -> kural atlanır


def test_zero_rating_becomes_none_and_valid_rating_kept():
    res = filter_products([P("Casper Excalibur Gaming", rating=0.0), P("Asus TUF Gaming RTX", rating=4.5)], KW)
    assert [p["rating"] for p in res] == [None, 4.5]


def test_extreme_low_price_removed():
    items = [P(f"Asus TUF Gaming A{i} RTX4050", f"{70000 + i * 1000} TL") for i in range(5)] + \
           [P("Gaming Laptop Mouse Pad", "49,90 TL"), P("Casper Gaming RTX Laptop", "99,00 TL")]
    res = filter_products(items, KW)
    assert all("Casper" not in n for n in names(res)) and len(res) == 5


def test_tracking_params_cleaned_search_param_kept():
    assert clean_url("https://x.com/p/1?gowitAdId=9&shopId=3") == "https://x.com/p/1"
    assert clean_url("https://x.com/p/1?color=black") == "https://x.com/p/1?color=black"


def test_non_gaming_keyword_does_not_apply_gaming_rule():
    res = filter_products([P("Acer Aspire 5 Laptop"), P("HP 250 G9 Laptop")], "Laptop")
    assert len(res) == 2


def test_stylus_and_airpods_removed():
    assert filter_products([P("Apple Pencil USB-C iPad Kalem", "4.199,00 TL")], KW) == []


def test_gaming_rule_can_be_disabled_per_site():
    items = [P("Acer Aspire Lite N4500", "17.999 TL"), P("Asus TUF Gaming RTX4050")]
    assert len(filter_products(items, KW, gaming_rule=False)) == 2
