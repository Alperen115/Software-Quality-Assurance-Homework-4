"""Uçtan uca orkestratör:  python main.py            (canlı: kullanıcıdan ürün adı ister)
                          python main.py --query "Gaming Laptop"
                          python main.py --use-mock --query "Gaming Laptop"    (scraping yerine mock veri)
                          --no-ai : OpenAI çağırma, yerel yedek analiz kullan (B planı)"""
import argparse
import logging
import re
import sys

import config
from analytics.ai_analyzer import analyze_with_ai
from analytics.data_processor import load_and_clean
from analytics.report_generator import build_all

VALID = re.compile(r"^[\w\s\-\.\+/&']{2,60}$", re.UNICODE)


def read_keyword(cli_value):
    """Req 1 — kullanıcı girdisi (+ doğrulama). --query verilirse sormaz."""
    while True:
        kw = (cli_value if cli_value is not None else input("Ürün adı / kategori girin: ")).strip()
        if len(kw) >= 2 and VALID.match(kw):
            return kw
        print("Hata: en az 2 karakterli, geçerli bir ürün adı girin (harf, rakam, boşluk, - . + / & ').")
        if cli_value is not None:
            raise SystemExit(2)


def main():
    ap = argparse.ArgumentParser(description="E-ticaret ürün karşılaştırma + AI analiz + otomatik rapor")
    ap.add_argument("--query", type=str, default=None, help="Aranacak ürün/kategori (verilmezse sorulur)")
    ap.add_argument("--use-mock", action="store_true", help="Scraping yerine data/mock_products.json kullan")
    ap.add_argument("--no-ai", action="store_true", help="OpenAI çağırma; yerel yedek analiz kullan")
    ap.add_argument("--headless", action="store_true", help="Tarayıcıyı gizli çalıştır (demo için önerilmez)")
    args = ap.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")

    keyword = read_keyword(args.query)
    if args.use_mock:
        logging.info("MOCK mod: %s", config.MOCK_JSON)
        json_path = config.MOCK_JSON
    else:
        from scrapers.runner import collect_products   # selenium yalnızca canlı modda gerekir
        json_path = collect_products(keyword, headless=args.headless)   # Req 1-3 + ekran görüntüleri

    df, stats, meta = load_and_clean(json_path)                                    # Req 4
    logging.info("Pandas: %d ham -> %d temiz ürün (%d mükerrer, %d geçersiz fiyat)", meta["raw_count"],
                 stats["count"], meta["dropped_duplicates"], meta["dropped_invalid_price"])
    ai_result = analyze_with_ai(df, stats, keyword, force_local=args.no_ai)        # Req 5
    if args.use_mock:                      # raporda başlık, aranan kelimeyi göstersin
        meta["search_keyword"] = keyword
    html_p, pdf_p = build_all(keyword, df, stats, ai_result, meta)                 # Req 6 + PDF
    print(f"\n[TAMAMLANDI] HTML: {html_p} | PDF: {pdf_p if pdf_p else 'üretilemedi (Chrome/Edge bulunamadı)'}")
    print(f"AI kaynağı: {ai_result.get('source')}")


if __name__ == "__main__":
    sys.exit(main())
