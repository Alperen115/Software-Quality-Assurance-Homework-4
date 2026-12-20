"""
SENG 311 Homework 4 — Part 2 Main Orchestrator (Alperen & Ahmet).

Usage:
  1. Live end-to-end run (3 e-commerce sites via Selenium + BeautifulSoup/lxml):
       python main.py
       python main.py --query "Gaming Laptop"

  2. Stage 2 run with shared mock dataset + live ChatGPT API (requires OPENAI_API_KEY in .env):
       python main.py --query "Gaming Laptop" --use-mock

  3. Offline layout preview (no scraping, no OpenAI API call):
       python main.py --query "Gaming Laptop" --use-mock --offline-demo
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path

from analytics.ai_analyzer import (
    analyze_products_with_ai,
    build_deterministic_fallback_analysis,
    build_manual_prompt,
    load_manual_ai_analysis,
)
from analytics.data_processor import load_and_process_products
from analytics.report_generator import generate_comparison_report
from scrapers.runner import collect_products

BASE_DIR = Path(__file__).resolve().parent

# Req 1 doğrulaması: 2-60 karakter; harf, rakam, boşluk ve - . + / & ' izinli
VALID_KEYWORD = re.compile(r"^[\w\s\-\.\+/&']{2,60}$", re.UNICODE)


def read_keyword(cli_value: str | None) -> str | None:
    """Req 1 — kullanıcı girdisi. --query verilirse sormaz; geçersizse None döner (CLI) veya yeniden sorar."""
    if cli_value is not None:
        kw = cli_value.strip()
        return kw if VALID_KEYWORD.match(kw) else None
    while True:
        kw = input("Ürün adı / kategori girin (örn. Gaming Laptop): ").strip()
        if VALID_KEYWORD.match(kw):
            return kw
        print("[HATA] En az 2 karakterli geçerli bir ürün adı girin (harf, rakam, boşluk, - . + / & ').")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Automated Web-Based Product Comparison System (Selenium + Pandas + ChatGPT)"
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help='Product name or category to search (e.g., "Gaming Laptop").',
    )
    parser.add_argument(
        "--input-json",
        type=str,
        default=None,
        help="Optional explicit path to a scraped product JSON file.",
    )
    parser.add_argument(
        "--use-mock",
        action="store_true",
        help="Use data/mock_products.json instead of running live Selenium scrapers.",
    )
    parser.add_argument(
        "--offline-demo",
        action="store_true",
        help="Use deterministic offline analysis preview instead of calling OpenAI API.",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run Selenium browsers without a visible window (not recommended for the live demo).",
    )
    parser.add_argument(
        "--write-prompt",
        action="store_true",
        help="API yoksa: ChatGPT'ye yapıştırılacak prompt'u data/ai_prompt.txt dosyasına yazar ve çıkar.",
    )
    parser.add_argument(
        "--ai-json",
        type=str,
        default=None,
        help="API yoksa: chatgpt.com'dan kopyalanan JSON yanıt dosyası (örn. data/ai_response.json).",
    )
    parser.add_argument(
        "--no-pdf",
        action="store_true",
        help="Skip optional PDF export and generate HTML report only.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")

    # Step 1: User Input (Requirement 1) + doğrulama
    keyword = read_keyword(args.query)
    if keyword is None:
        print("[HATA] Geçersiz arama kelimesi: en az 2 karakter, harf/rakam/boşluk ve - . + / & ' kullanın.")
        return 2

    # Step 2 & 3: Data Collection (Requirements 2 & 3 — Ahmet) or Mock Contract
    if args.input_json:
        json_path = Path(args.input_json)
        print(f"[1/4] Loading explicit product JSON: {json_path}")
    elif args.use_mock:
        json_path = BASE_DIR / "data" / "mock_products.json"
        print(f"[1/4] Using shared mock contract dataset: {json_path}")
    else:
        print(f"[1/4] Searching e-commerce sites with Selenium for: '{keyword}' ...")
        json_path = collect_products(keyword, output_json=BASE_DIR / "data" / "raw_products.json",
                                     headless=args.headless)

    # Step 4: Pandas Data Processing & Missing-Value Handling (Requirement 4 — Alperen)
    print("[2/4] Processing product data into structured Pandas DataFrame...")
    dataset = load_and_process_products(json_path, export_csv=True)
    effective_keyword = keyword

    print(
        f"      -> Valid products: {dataset.stats['valid_product_count']} "
        f"(raw: {dataset.stats['total_raw_records']}, "
        f"duplicates removed: {dataset.stats['duplicates_removed']}, "
        f"missing ratings preserved as NaN: {dataset.stats['missing_rating_count']})"
    )
    print(
        f"      -> Price range: {dataset.stats['min_price_display']} "
        f"to {dataset.stats['max_price_display']} "
        f"(avg: {dataset.stats['avg_price_display']})"
    )

    if args.write_prompt:
        prompt_path = BASE_DIR / "data" / "ai_prompt.txt"
        prompt_path.write_text(build_manual_prompt(effective_keyword, dataset.df, dataset.stats), encoding="utf-8")
        print(f"\n[PROMPT HAZIR] {prompt_path}")
        print("  1) Dosyanın TÜM içeriğini kopyalayıp chatgpt.com'da yeni bir sohbete yapıştırın.")
        print("  2) ChatGPT'nin verdiği JSON yanıtı kopyalayıp data\\ai_response.json olarak kaydedin.")
        print('  3) python main.py --query "' + effective_keyword + '" --input-json ' + str(json_path) + " --ai-json data\\ai_response.json")
        return 0

    # Step 5: AI-Based Analysis (Requirement 5 — Alperen)
    if args.ai_json:
        print(f"[3/4] Loading ChatGPT analysis copied from chatgpt.com: {args.ai_json}")
        ai_result = load_manual_ai_analysis(args.ai_json, dataset.df)
        for w in ai_result.get("consistency_warnings", []):
            print(f"[UYARI] Tutarlılık: {w}")
    elif args.offline_demo:
        print("[3/4] Running offline deterministic preview analyzer (--offline-demo)...")
        ai_result = build_deterministic_fallback_analysis(effective_keyword, dataset.df, dataset.stats)
    else:
        print("[3/4] Sending cleaned product dataset to OpenAI ChatGPT API...")
        try:
            ai_result = analyze_products_with_ai(effective_keyword, dataset.df, dataset.stats)
        except Exception as exc:   # API anahtarı yok / kota / ağ hatası -> demo çökmesin (B planı)
            print(f"[UYARI] ChatGPT analizi alınamadı: {exc}")
            print("        Yedek (offline) analiz kullanılıyor; raporda 'Offline Deterministic Preview' "
                  "olarak AÇIKÇA etiketlenir. Gerçek AI çıktısı için .env içine OPENAI_API_KEY girin.")
            ai_result = build_deterministic_fallback_analysis(effective_keyword, dataset.df, dataset.stats)

    # Step 6: Automated Report Generation + Optional PDF (Requirement 6 — Alperen)
    print("[4/4] Generating automated comparison report (HTML + PDF)...")
    html_path, pdf_path = generate_comparison_report(
        keyword=effective_keyword,
        df=dataset.df,
        stats=dataset.stats,
        ai_analysis=ai_result,
        metadata=dataset.metadata,
        output_dir=BASE_DIR / "output",
        export_pdf=not args.no_pdf,
    )

    print("\n=== PIPELINE COMPLETED SUCCESSFULLY ===")
    print(f"  CSV Dataset : {dataset.csv_path}")
    print(f"  HTML Report : {html_path}")
    print(f"  PDF Report  : {pdf_path if pdf_path else 'Skipped / browser unavailable'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
