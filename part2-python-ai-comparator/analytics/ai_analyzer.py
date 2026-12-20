"""
Requirement 5 — AI-Based Analysis (Alperen):
Sends structured Pandas product data to OpenAI ChatGPT API and retrieves:
  1. Identification of the cheapest product.
  2. Identification of the highest-rated product.
  3. Comparison of price and customer ratings.
  4. Three recommended products with clear explanations.
  5. A concise final conclusion for the automated report.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import os
import time
from typing import Any, Dict, List, Optional

import pandas as pd
from dotenv import load_dotenv

SYSTEM_PROMPT = """You are an expert e-commerce product analyst and Software Quality Assurance assistant.
Analyze ONLY the exact product dataset provided to you. Never invent products, prices, ratings, or review counts.
If a product's rating or review count is "Not Available", explicitly acknowledge that it is unavailable rather than treating it as 0.

Return ONLY valid JSON matching this exact schema (in clear, professional English):
{
  "cheapest_product": {
    "name": "Exact product name from dataset",
    "site": "Exact source_site from dataset",
    "price": "Formatted price from dataset",
    "explanation": "2-3 sentences explaining why this is the cheapest option and any trade-offs (rating/specs)."
  },
  "highest_rated_product": {
    "name": "Exact product name from dataset",
    "site": "Exact source_site from dataset",
    "rating": "Rating display from dataset",
    "review_count": "Review count display from dataset",
    "explanation": "2-3 sentences explaining why this product leads in customer satisfaction and reliability."
  },
  "price_and_rating_comparison": "A thorough, well-structured paragraph (4-6 sentences) comparing price distribution across sites against customer ratings and review volumes, noting value-for-money patterns, outliers, and how unrated products affect confidence.",
  "recommended_products": [
    {
      "rank": 1,
      "category": "Best Overall Value (Price/Performance)",
      "name": "Exact product name from dataset",
      "site": "Exact source_site",
      "price": "Formatted price",
      "rating": "Rating display",
      "explanation": "Detailed justification explaining why this is the #1 balanced recommendation."
    },
    {
      "rank": 2,
      "category": "Best Budget Choice",
      "name": "Exact product name from dataset",
      "site": "Exact source_site",
      "price": "Formatted price",
      "rating": "Rating display",
      "explanation": "Detailed justification for budget-conscious buyers."
    },
    {
      "rank": 3,
      "category": "Best Premium / Top-Rated Choice",
      "name": "Exact product name from dataset",
      "site": "Exact source_site",
      "price": "Formatted price",
      "rating": "Rating display",
      "explanation": "Detailed justification for buyers prioritizing top ratings and build quality."
    }
  ],
  "final_conclusion": "A clear 3-4 sentence closing buying recommendation summarizing which option fits which buyer profile."
}
"""


def _serialize_products_for_prompt(df: pd.DataFrame) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    for idx, row in df.iterrows():
        records.append(
            {
                "id": int(idx) + 1,
                "site": str(row["source_site"]),
                "name": str(row["product_name"]),
                "price_numeric": float(row["price_numeric"]),
                "price_display": str(row["price_display"]),
                "rating": None if pd.isna(row["rating"]) else float(row["rating"]),
                "rating_display": str(row["rating_display"]),
                "review_count": None if pd.isna(row["review_count"]) else int(row["review_count"]),
                "review_count_display": str(row["review_count_display"]),
                "data_status": str(row["data_status"]),
                "product_url": str(row["product_url"]),
            }
        )
    return records


def _build_user_prompt(keyword: str, df: pd.DataFrame, stats: Dict[str, Any]) -> str:
    """API ve elle (chatgpt.com) kullanım için ortak kullanıcı verisi (JSON metni)."""
    products_payload = _serialize_products_for_prompt(df)
    return json.dumps(
        {
            "search_keyword": keyword,
            "verified_pandas_summary": {
                "valid_product_count": stats["valid_product_count"],
                "min_price": stats["min_price_display"],
                "average_price": stats["avg_price_display"],
                "median_price": stats["median_price_display"],
                "max_price": stats["max_price_display"],
                "average_rating_excluding_missing": stats["avg_rating_display"],
                "missing_rating_count": stats["missing_rating_count"],
                "cheapest_verified": stats["cheapest_product"],
                "highest_rated_verified": stats["highest_rated_product"],
            },
            "products": products_payload,
        },
        ensure_ascii=False,
        indent=2,
    )


def build_manual_prompt(keyword: str, df: pd.DataFrame, stats: Dict[str, Any]) -> str:
    """API kullanılamadığında: chatgpt.com'a yapıştırılacak tam metin (talimat + veri)."""
    return (
        "Aşağıda bir TALİMAT ve ürün VERİSİ var. Talimata uy ve YALNIZCA geçerli bir JSON nesnesi döndür "
        "(markdown, kod bloğu işareti veya açıklama ekleme).\n\n=== TALİMAT ===\n"
        + SYSTEM_PROMPT
        + "\n\n=== VERİ (JSON) ===\n"
        + _build_user_prompt(keyword, df, stats)
        + "\n"
    )


def _extract_json_object(text: str) -> Dict[str, Any]:
    t = text.strip().lstrip("\ufeff")
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", t, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        t = fence.group(1)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        i, j = t.find("{"), t.rfind("}")
        if i < 0 or j <= i:
            raise ValueError("Dosyada JSON nesnesi bulunamadı.")
        return json.loads(t[i : j + 1])


def _consistency_warnings(ai: Dict[str, Any], df: pd.DataFrame) -> List[str]:
    """AI'nin bahsettiği ürünler gerçekten veri setinde var mı? (halüsinasyon kontrolü; yalnızca uyarır)"""
    names = [str(n).lower() for n in df["product_name"]]

    def known(n: Any) -> bool:
        n = str(n or "").lower().strip()
        key = n[:25]
        return bool(key) and any(key in x or x[:25] in n for x in names)

    warns: List[str] = []
    for label, item in [("cheapest_product", ai.get("cheapest_product")),
                        ("highest_rated_product", ai.get("highest_rated_product"))]:
        if isinstance(item, dict) and item.get("name") and not known(item["name"]):
            warns.append(f"{label}: '{item['name']}' veri setinde bulunamadı")
    for r in ai.get("recommended_products", []):
        if isinstance(r, dict) and r.get("name") and not known(r["name"]):
            warns.append(f"recommended_products: '{r['name']}' veri setinde bulunamadı")
    return warns


def load_manual_ai_analysis(path: "str | Path", df: pd.DataFrame) -> Dict[str, Any]:
    """chatgpt.com'dan kopyalanan JSON yanıtını okur, doğrular ve rapora uygun biçimde etiketler."""
    raw = Path(path).read_text(encoding="utf-8")
    data = _validate_ai_payload(_extract_json_object(raw))
    data["analysis_engine"] = "ChatGPT (chatgpt.com web arayüzü — çıktı elle kopyalandı, API kullanılmadı)"
    data["is_live_ai"] = True
    data["consistency_warnings"] = _consistency_warnings(data, df)
    return data


def _validate_ai_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    required_keys = [
        "cheapest_product",
        "highest_rated_product",
        "price_and_rating_comparison",
        "recommended_products",
        "final_conclusion",
    ]
    missing = [k for k in required_keys if k not in data]
    if missing:
        raise ValueError(f"AI JSON response missing required keys: {missing}")

    recs = data.get("recommended_products")
    if not isinstance(recs, list) or len(recs) < 3:
        raise ValueError("AI JSON response must include at least 3 recommended products.")

    data["recommended_products"] = recs[:3]
    return data


def analyze_products_with_ai(
    keyword: str,
    df: pd.DataFrame,
    stats: Dict[str, Any],
    model: Optional[str] = None,
    max_retries: int = 2,
) -> Dict[str, Any]:
    """
    Calls OpenAI ChatGPT API (`chat.completions.create`) with strict JSON output mode
    to generate all four mandatory analytical insights plus a final conclusion.
    """
    load_dotenv()

    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key or "REPLACE_WITH_YOUR_API_KEY" in api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is missing or still uses the placeholder value. "
            "Please copy `.env.example` to `.env` and add your valid OpenAI API key, "
            "or run with `--offline-demo` to preview the report layout without an API call."
        )

    chosen_model = (model or os.getenv("OPENAI_MODEL") or "gpt-4o-mini").strip()

    from openai import OpenAI

    client = OpenAI(api_key=api_key, timeout=45.0)
    products_payload = _serialize_products_for_prompt(df)

    user_prompt = _build_user_prompt(keyword, df, stats)

    last_error: Optional[Exception] = None
    for attempt in range(1, max_retries + 2):
        try:
            response = client.chat.completions.create(
                model=chosen_model,
                temperature=0.2,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            )
            raw_content = response.choices[0].message.content or ""
            parsed = json.loads(raw_content)
            validated = _validate_ai_payload(parsed)
            validated["analysis_engine"] = f"OpenAI ChatGPT API ({chosen_model})"
            validated["is_live_ai"] = True
            return validated
        except Exception as exc:
            last_error = exc
            if attempt <= max_retries:
                time.sleep(1.5 * attempt)

    raise RuntimeError(f"OpenAI API analysis failed after {max_retries + 1} attempts: {last_error}")


def build_deterministic_fallback_analysis(
    keyword: str,
    df: pd.DataFrame,
    stats: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Deterministic offline preview analyzer used ONLY when explicitly requested via `--offline-demo`
    or in unit tests, so the Pandas + HTML + PDF pipeline can be verified without spending API credits.
    """
    cheapest = stats["cheapest_product"]
    highest = stats["highest_rated_product"] or cheapest

    # Compute a transparent value score for rated products (higher rating & lower price -> higher score)
    scored = df.copy()
    p_min = scored["price_numeric"].min()
    p_max = scored["price_numeric"].max()
    price_span = max(p_max - p_min, 1.0)
    scored["_price_score"] = 1.0 - ((scored["price_numeric"] - p_min) / price_span)
    scored["_rating_norm"] = scored["rating"].fillna(scored["rating"].mean(skipna=True) or 4.0) / 5.0
    scored["_review_bonus"] = scored["review_count"].fillna(0).astype(float).clip(upper=250) / 250.0
    scored["_value_score"] = (
        0.45 * scored["_rating_norm"]
        + 0.40 * scored["_price_score"]
        + 0.15 * scored["_review_bonus"]
    )

    rated_only = scored.dropna(subset=["rating"]).sort_values("_value_score", ascending=False)
    best_value_row = rated_only.iloc[0] if not rated_only.empty else scored.iloc[0]

    # Pick 3 distinct products for the 3 recommendation slots
    selected_names = {str(best_value_row["product_name"])}

    budget_candidates = scored.sort_values(by=["price_numeric", "_rating_norm"], ascending=[True, False])
    budget_row = budget_candidates.iloc[0]
    for _, cand in budget_candidates.iterrows():
        if str(cand["product_name"]) not in selected_names:
            budget_row = cand
            break
    selected_names.add(str(budget_row["product_name"]))

    premium_candidates = scored.dropna(subset=["rating"]).sort_values(
        by=["rating", "review_count"], ascending=[False, False]
    )
    if premium_candidates.empty:
        premium_candidates = scored.sort_values("price_numeric", ascending=False)
    premium_row = premium_candidates.iloc[0]
    for _, cand in premium_candidates.iterrows():
        if str(cand["product_name"]) not in selected_names:
            premium_row = cand
            break

    return {
        "analysis_engine": "Offline Deterministic Preview (Set OPENAI_API_KEY in .env for Live ChatGPT)",
        "is_live_ai": False,
        "cheapest_product": {
            "name": cheapest["product_name"],
            "site": cheapest["source_site"],
            "price": cheapest["price_display"],
            "explanation": (
                f"Listed on {cheapest['source_site']} at {cheapest['price_display']}, this is the most affordable "
                f"option among the {stats['valid_product_count']} analyzed '{keyword}' products. "
                f"It sits well below the dataset average of {stats['avg_price_display']} "
                f"(rating: {cheapest['rating_display']}, reviews: {cheapest['review_count_display']})."
            ),
        },
        "highest_rated_product": {
            "name": highest["product_name"],
            "site": highest["source_site"],
            "rating": highest["rating_display"],
            "review_count": highest["review_count_display"],
            "explanation": (
                f"Achieving {highest['rating_display']} across {highest['review_count_display']} customer reviews "
                f"on {highest['source_site']}, this product leads overall buyer satisfaction. "
                f"Its price ({highest['price_display']}) reflects its strong customer confidence."
            ),
        },
        "price_and_rating_comparison": (
            f"Across {stats['sites_count']} e-commerce platforms and {stats['valid_product_count']} valid listings for "
            f"'{keyword}', prices span from {stats['min_price_display']} to {stats['max_price_display']} "
            f"(average: {stats['avg_price_display']}, median: {stats['median_price_display']}). "
            f"Higher-priced models generally correlate with stronger ratings (mean rating excluding missing data: "
            f"{stats['avg_rating_display']}), while mid-range options deliver competitive satisfaction at significantly "
            f"lower cost. Notably, {stats['missing_rating_count']} product(s) lacked customer ratings and were "
            f"appropriately preserved as unavailable (NaN) rather than zero-imputed so averages remain unbiased."
        ),
        "recommended_products": [
            {
                "rank": 1,
                "category": "Best Overall Value (Price/Performance)",
                "name": str(best_value_row["product_name"]),
                "site": str(best_value_row["source_site"]),
                "price": str(best_value_row["price_display"]),
                "rating": str(best_value_row["rating_display"]),
                "explanation": (
                    f"Delivers an optimal balance between competitive pricing ({best_value_row['price_display']}), "
                    f"high customer satisfaction ({best_value_row['rating_display']}), and verified review volume "
                    f"({best_value_row['review_count_display']} reviews) on {best_value_row['source_site']}."
                ),
            },
            {
                "rank": 2,
                "category": "Best Budget Choice",
                "name": str(budget_row["product_name"]),
                "site": str(budget_row["source_site"]),
                "price": str(budget_row["price_display"]),
                "rating": str(budget_row["rating_display"]),
                "explanation": (
                    f"Ideal for cost-sensitive shoppers looking to stay far below the {stats['avg_price_display']} "
                    f"market average while still choosing a listed product from {budget_row['source_site']}."
                ),
            },
            {
                "rank": 3,
                "category": "Best Premium / Top-Rated Choice",
                "name": str(premium_row["product_name"]),
                "site": str(premium_row["source_site"]),
                "price": str(premium_row["price_display"]),
                "rating": str(premium_row["rating_display"]),
                "explanation": (
                    f"Stands out with {premium_row['rating_display']} customer rating and "
                    f"{premium_row['review_count_display']} reviews on {premium_row['source_site']}, making it the "
                    f"top pick when maximum reliability and customer satisfaction outweigh upfront price."
                ),
            },
        ],
        "final_conclusion": (
            f"For most buyers searching for '{keyword}', {best_value_row['product_name']} "
            f"({best_value_row['price_display']} on {best_value_row['source_site']}) offers the strongest overall "
            f"price-to-rating balance. Budget-focused buyers can minimize spend with {budget_row['product_name']} "
            f"({budget_row['price_display']}), whereas quality-first buyers should select {premium_row['product_name']} "
            f"({premium_row['rating_display']})."
        ),
    }
