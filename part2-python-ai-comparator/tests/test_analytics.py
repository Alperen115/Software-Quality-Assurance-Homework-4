"""
Automated unit & integration tests for Part 2 Analytics, AI Parsing, and Report Generation (Alperen).
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from analytics.ai_analyzer import (
    analyze_products_with_ai,
    build_deterministic_fallback_analysis,
)
from analytics.data_processor import (
    load_and_process_products,
    parse_price,
    parse_rating,
    parse_review_count,
)
from analytics.report_generator import generate_comparison_report

BASE_DIR = Path(__file__).resolve().parents[1]
MOCK_JSON = BASE_DIR / "data" / "mock_products.json"


def test_parse_price_formats():
    assert parse_price("43.999,00 TL") == 43999.0
    assert parse_price("33.499,90₺") == 33499.9
    assert parse_price("31.999 TL") == 31999.0
    assert parse_price("$1,299.50") == 1299.5
    assert parse_price(24999) == 24999.0
    assert parse_price(None) is None
    assert parse_price("Out of stock") is None


def test_parse_rating_and_reviews():
    assert parse_rating("4,8") == 4.8
    assert parse_rating("4.7 / 5") == 4.7
    assert pd.isna(parse_rating(None))
    assert pd.isna(parse_rating("N/A"))
    assert pd.isna(parse_rating(6.5))

    assert parse_review_count(214) == 214
    assert parse_review_count("(1.250 reviews)") == 1250
    assert pd.isna(parse_review_count(None))
    assert pd.isna(parse_review_count(""))


def test_pandas_processing_dedup_and_missing_values():
    dataset = load_and_process_products(MOCK_JSON, export_csv=False)
    df = dataset.df
    stats = dataset.stats

    # mock_products.json has 13 raw items including 1 duplicate -> 12 unique valid products (>= 10)
    assert stats["total_raw_records"] == 13
    assert stats["duplicates_removed"] == 1
    assert stats["valid_product_count"] == 12
    assert stats["sites_count"] == 3

    # Missing ratings/reviews are preserved as NaN / pd.NA (never zero-filled)
    assert stats["missing_rating_count"] == 2
    assert stats["missing_review_count"] == 3
    assert df["rating"].isna().sum() == 2
    assert (df.loc[df["rating"].isna(), "rating_display"] == "Not Available").all()

    # Cheapest & highest-rated checks
    assert stats["cheapest_product"]["price_numeric"] == 24999.0
    assert stats["highest_rated_product"]["rating"] == 4.9
    assert int(df["is_cheapest"].sum()) == 1
    assert int(df["is_highest_rated"].sum()) == 1


def test_openai_analyzer_parses_structured_json(monkeypatch):
    dataset = load_and_process_products(MOCK_JSON, export_csv=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-fake-key-for-unit-test")

    fake_ai_json = {
        "cheapest_product": {
            "name": dataset.stats["cheapest_product"]["product_name"],
            "site": dataset.stats["cheapest_product"]["source_site"],
            "price": dataset.stats["cheapest_product"]["price_display"],
            "explanation": "Lowest price in the dataset.",
        },
        "highest_rated_product": {
            "name": dataset.stats["highest_rated_product"]["product_name"],
            "site": dataset.stats["highest_rated_product"]["source_site"],
            "rating": "4.9 / 5.0",
            "review_count": "94",
            "explanation": "Highest customer rating.",
        },
        "price_and_rating_comparison": "Higher-priced laptops achieve slightly better ratings.",
        "recommended_products": [
            {"rank": 1, "category": "Best Value", "name": "ASUS TUF", "site": "Hepsiburada", "price": "43.999,00 TL", "rating": "4.8 / 5.0", "explanation": "Great balance."},
            {"rank": 2, "category": "Budget", "name": "Lenovo IdeaPad", "site": "Vatan Bilgisayar", "price": "24.999,00 TL", "rating": "4.3 / 5.0", "explanation": "Cheapest."},
            {"rank": 3, "category": "Premium", "name": "ASUS ROG Strix", "site": "N11", "price": "58.499,50 TL", "rating": "4.9 / 5.0", "explanation": "Top rated."},
        ],
        "final_conclusion": "ASUS TUF provides the best overall balance for most buyers.",
    }

    fake_message = MagicMock()
    fake_message.content = json.dumps(fake_ai_json)
    fake_choice = MagicMock()
    fake_choice.message = fake_message
    fake_response = MagicMock()
    fake_response.choices = [fake_choice]

    with patch("openai.OpenAI") as mock_client_cls:
        mock_client_cls.return_value.chat.completions.create.return_value = fake_response
        result = analyze_products_with_ai("Gaming Laptop", dataset.df, dataset.stats)

    assert result["is_live_ai"] is True
    assert len(result["recommended_products"]) == 3
    assert result["cheapest_product"]["price"] == "24.999,00 TL"


def test_report_generation_contains_all_5_mandatory_sections(tmp_path):
    dataset = load_and_process_products(MOCK_JSON, export_csv=False)
    ai_preview = build_deterministic_fallback_analysis("Gaming Laptop", dataset.df, dataset.stats)

    html_path, _ = generate_comparison_report(
        keyword="Gaming Laptop",
        df=dataset.df,
        stats=dataset.stats,
        ai_analysis=ai_preview,
        metadata=dataset.metadata,
        output_dir=tmp_path,
        export_pdf=False,
    )

    assert html_path.exists()
    content = html_path.read_text(encoding="utf-8")
    assert "User's Original Search Keyword" in content
    assert "Gaming Laptop" in content
    assert "Collected Product Information" in content
    assert "Product Comparison Table" in content
    assert "AI-Generated Analysis" in content
    assert "Three Recommended Products" in content
    assert "Final Conclusion" in content
    assert "Not Available" in content
    assert "<svg" in content
    assert "Products by E-Commerce Site" in content
    assert "Price Tier Distribution" in content
    assert "Data Completeness" in content
