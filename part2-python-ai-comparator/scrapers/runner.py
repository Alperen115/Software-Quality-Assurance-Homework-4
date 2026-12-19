"""scrapers.run_all — 3 siteyi sırayla tarar, hata veren siteyi loglayıp devam eder, yedek siteyi kullanır."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path

import config
from scrapers.site1_scraper import Site1Scraper
from scrapers.site2_scraper import Site2Scraper
from scrapers.site3_scraper import Site3Scraper
from scrapers.site4_backup_scraper import BackupScraper

log = logging.getLogger("runner")


def collect_products(keyword: str, output_json: str | Path | None = None, headless: bool = False) -> Path:
    scrapers = [Site1Scraper(headless), Site2Scraper(headless), Site3Scraper(headless)]
    backup = BackupScraper(headless)
    products: list[dict] = []
    searched: list[str] = []
    shots: list[str] = []

    def run_one(i, total, sc):
        log.info("[%d/%d] %s taranıyor...", i, total, sc.SITE_NAME)
        try:
            found = sc.run(keyword)
        except Exception as e:   # tek site çökerse diğerleriyle devam
            log.error("[%s] HATA: %s", sc.SITE_NAME, e)
            found = []
        if found:
            products.extend(found)
            searched.append(sc.SITE_NAME)
            if sc.screenshot_path:
                shots.append(sc.screenshot_path)
        log.info("[%s] toplam şu ana kadar: %d ürün", sc.SITE_NAME, len(products))

    for i, sc in enumerate(scrapers, 1):
        run_one(i, len(scrapers), sc)

    if len(products) < config.MIN_TOTAL_PRODUCTS or len(searched) < 3:
        log.warning("Yetersiz veri (%d ürün, %d site) -> yedek site deneniyor.", len(products), len(searched))
        run_one(4, 4, backup)

    if not products:
        raise RuntimeError("Hiçbir siteden ürün alınamadı. Seçicileri / bağlantıyı kontrol edin "
                           "veya `--use-mock` ile çalıştırın.")
    if len(products) < config.MIN_TOTAL_PRODUCTS:
        log.warning("UYARI: yalnızca %d ürün toplandı (hedef ≥ %d).", len(products), config.MIN_TOTAL_PRODUCTS)

    tz = timezone(timedelta(hours=3))
    payload = {"search_keyword": keyword, "collected_at": datetime.now(tz).isoformat(timespec="seconds"),
               "sites_searched": searched, "screenshots": shots, "products": products}
    out = Path(output_json) if output_json else config.RAW_JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("raw_products.json yazıldı: %s", out)
    return out
