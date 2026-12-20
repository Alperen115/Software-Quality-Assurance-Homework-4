"""scrapers.run_all — 3 siteyi sırayla tarar, hata veren siteyi loglayıp devam eder, yedek siteyi kullanır.

Akış: her siteden hedefin 2 katı aday çekilir -> site bazında gevşek alaka filtresi (aksesuar, liste linki, uç fiyat)
-> tüm siteler birleşince "oyun belirtisi" kuralı birleşik listeye uygulanır -> site başına hedefe indirilir.
(Oyun kuralı site bazında uygulanınca az ürünlü sitede devre dışı kalıyordu.)
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path

import config
from scrapers.relevance_filter import filter_products
from scrapers.site1_scraper import Site1Scraper
from scrapers.site2_scraper import Site2Scraper
from scrapers.site3_scraper import Site3Scraper
from scrapers.site4_backup_scraper import BackupScraper

log = logging.getLogger("runner")

CANDIDATE_FACTOR = 2   # filtre sonrası yeterli ürün kalsın diye site başına hedefin 2 katı aday çekilir


def collect_products(keyword: str, output_json: str | Path | None = None, headless: bool = False) -> Path:
    scrapers = [Site1Scraper(headless), Site2Scraper(headless), Site3Scraper(headless)]
    backup = BackupScraper(headless)
    candidates: list[dict] = []          # site bazında gevşek filtreden geçenler
    site_shots: dict[str, str] = {}      # site adı -> ekran görüntüsü yolu

    def run_one(i, total, sc):
        log.info("[%d/%d] %s taranıyor...", i, total, sc.SITE_NAME)
        try:
            raw = sc.run(keyword, limit=config.PRODUCTS_PER_SITE * CANDIDATE_FACTOR)
            found = filter_products(raw, keyword, gaming_rule=False)
            log.info("[%s] %d aday -> %d uygun ürün (site filtresi)", sc.SITE_NAME, len(raw), len(found))
        except Exception as e:   # tek site çökerse diğerleriyle devam
            log.error("[%s] HATA: %s", sc.SITE_NAME, e)
            found = []
        if found:
            candidates.extend(found)
            if sc.screenshot_path:
                site_shots[sc.SITE_NAME] = sc.screenshot_path

    def finalize() -> list[dict]:
        kept = filter_products(candidates, keyword)            # birleşik listede oyun kuralı dahil
        per_site: dict[str, int] = {}
        out: list[dict] = []
        for p in kept:
            n = per_site.get(p["source_site"], 0) + 1
            per_site[p["source_site"]] = n
            if n <= config.PRODUCTS_PER_SITE:
                out.append(p)
        return out

    for i, sc in enumerate(scrapers, 1):
        run_one(i, len(scrapers), sc)
    products = finalize()
    searched = list(dict.fromkeys(p["source_site"] for p in products))

    if len(products) < config.MIN_TOTAL_PRODUCTS or len(searched) < 3:
        log.warning("Yetersiz veri (%d ürün, %d site) -> yedek site deneniyor.", len(products), len(searched))
        run_one(4, 4, backup)
        products = finalize()
        searched = list(dict.fromkeys(p["source_site"] for p in products))

    if not products:
        raise RuntimeError("Hiçbir siteden ürün alınamadı. Seçicileri / bağlantıyı kontrol edin "
                           "veya `--use-mock` ile çalıştırın.")
    if len(products) < config.MIN_TOTAL_PRODUCTS:
        log.warning("UYARI: yalnızca %d ürün toplandı (hedef ≥ %d).", len(products), config.MIN_TOTAL_PRODUCTS)
    for site in searched:
        log.info("[%s] nihai ürün sayısı: %d", site, sum(1 for p in products if p["source_site"] == site))
    log.info("Toplam nihai ürün: %d (%d site)", len(products), len(searched))

    shots = [site_shots[s] for s in searched if s in site_shots]
    tz = timezone(timedelta(hours=3))
    payload = {"search_keyword": keyword, "collected_at": datetime.now(tz).isoformat(timespec="seconds"),
               "sites_searched": searched, "screenshots": shots, "products": products}
    out = Path(output_json) if output_json else config.RAW_JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("raw_products.json yazıldı: %s", out)
    return out
