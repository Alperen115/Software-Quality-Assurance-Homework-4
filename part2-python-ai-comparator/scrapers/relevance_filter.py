"""Scraping sonrası ürün temizleme (alaka filtresi).

Elenenler: liste/kategori sayfası linkleri, aksesuar ve başka kategori ürünleri, uç (çok düşük) fiyatlar,
ve "gaming" aramasında oyun belirtisi taşımayan (gaming/RTX/GTX/Radeon...) sıradan laptoplar.
Geçersiz puanı (0) None yapar, takip parametreli URL'leri sadeleştirir.

Kullanım (runner.py içinde, JSON yazılmadan önce):
    products = filter_products(products, keyword)
"""
from __future__ import annotations

import logging
import re
import statistics
from urllib.parse import urlsplit, urlunsplit

log = logging.getLogger("relevance_filter")

# Türkçe ekler alabilen kelimeler: kelime başı eşleşmesi (çanta -> çantası, klavye -> klavyesi ...)
ACCESSORY_PREFIXES = ["soğutucu", "sogutucu", "çanta", "canta", "mouse pad", "mousepad", "klavye", "kılıf", "kilif",
                      "kulaklık", "kulaklik", "ütü", "telefon", "adaptör", "adaptor", "şarj", "sarj", "aksesuar",
                      "yazıcı", "süpürge", "pencil", "kalem", "airpods", "hoparlör", "hoparlor",
                      "televizyon", "powerbank", "akıllı saat"]
# Kısa / belirsiz kelimeler: SADECE tam kelime ("Standart" ve "Kablosuz" yanlışlıkla elenmesin)
ACCESSORY_EXACT = ["stand", "standı", "standi", "kablo", "fare", "mouse", "utu"]
# "tablet" sadece "Tablet Modlu Laptop" gibi 2'si 1 arada ürünlerde serbest
TABLET = re.compile(r"\btablet\b(?!\s*mod)")

GAMING_MARK = re.compile(r"gaming|oyun|rtx|gtx|geforce|radeon|\brx ?\d{3,4}\b")
MIN_STRICT_KEEP = 6      # oyun kuralı bundan az ürün bırakırsa gevşek listeye dönülür

_NUM = re.compile(r"\d[\d.,]*")


def _price(raw) -> float | None:
    m = _NUM.search(str(raw or ""))
    if not m:
        return None
    s = m.group()
    d, c = s.rfind("."), s.rfind(",")
    if d >= 0 and c >= 0:
        s = s.replace(".", "").replace(",", ".") if c > d else s.replace(",", "")
    elif c >= 0:
        s = s.replace(",", "") if len(s) - c - 1 == 3 else s.replace(",", ".")
    elif d >= 0 and len(s) - d - 1 == 3:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def clean_url(url: str) -> str:
    """Reklam / takip parametrelerini (gowitAdId, shopId, utm_*) atar; ?q= gibi arama parametresi taşıyorsa dokunmaz."""
    parts = urlsplit(url)
    if any(k in parts.query for k in ("gowitAdId", "shopId", "utm_")):
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    return url


def _is_listing_page(p: dict, keyword: str) -> bool:
    url = p["product_url"].lower()
    pq = urlsplit(url)
    if "/arama" in pq.path or "q=" in pq.query or "?s=" in url:
        return True
    return p["product_name"].strip().lower() == keyword.strip().lower()


def _accessory_hit(name: str, kw: str) -> str | None:
    for w in ACCESSORY_PREFIXES:
        if w not in kw and re.search(rf"\b{re.escape(w)}", name):
            return w
    for w in ACCESSORY_EXACT:
        if w not in kw and re.search(rf"\b{re.escape(w)}\b", name):
            return w
    if "tablet" not in kw and TABLET.search(name):
        return "tablet"
    return None


def filter_products(products: list[dict], keyword: str, min_price_ratio: float = 0.15,
                    gaming_rule: bool = True) -> list[dict]:
    kw = keyword.lower()
    kept: list[dict] = []
    for p in products:
        name = p["product_name"].lower()
        if _is_listing_page(p, keyword):
            log.info("Elendi (liste/kategori sayfası): %s", p["product_name"]); continue
        hit = _accessory_hit(name, kw)
        if hit:
            log.info("Elendi (alakasız ürün: '%s'): %s", hit, p["product_name"]); continue
        q = dict(p)
        q["product_url"] = clean_url(p["product_url"])
        r = q.get("rating")
        q["rating"] = r if isinstance(r, (int, float)) and 0 < r <= 5 else None   # 0 = "puan yok"
        kept.append(q)

    if gaming_rule and ("gaming" in kw or "oyun" in kw) and kept:                                  # sıradan laptopları ele
        strict = [p for p in kept if GAMING_MARK.search(p["product_name"].lower())]
        if len(strict) >= MIN_STRICT_KEEP:
            for p in kept:
                if p not in strict:
                    log.info("Elendi (oyun belirtisi yok): %s", p["product_name"])
            kept = strict
        else:
            log.warning("Oyun filtresi atlandı (yalnızca %d ürün kalırdı)", len(strict))

    prices = [x for x in (_price(p["price_raw"]) for p in kept) if x]
    if len(prices) >= 4:
        floor = statistics.median(prices) * min_price_ratio
        out = []
        for p in kept:
            v = _price(p["price_raw"])
            if v is None or v < floor:
                log.info("Elendi (fiyat uç değer %.2f < %.2f): %s", v or 0, floor, p["product_name"]); continue
            out.append(p)
        kept = out
    return kept
