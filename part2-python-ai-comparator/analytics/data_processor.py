"""
Requirement 4 — Data Processing (Alperen):
Organizes scraped e-commerce product data into a structured Pandas DataFrame,
normalizes Turkish & international currency formats, removes duplicates,
handles missing or unavailable fields appropriately, and computes verified statistics.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class ProcessedDataset:
    """Container holding the cleaned Pandas DataFrame, summary statistics, and metadata."""

    df: pd.DataFrame
    stats: Dict[str, Any]
    metadata: Dict[str, Any]
    csv_path: Optional[Path] = None


def parse_price(raw_price: Any) -> Optional[float]:
    """
    Converts Turkish or international price strings into a clean float value.

    Examples:
        "43.999,00 TL" -> 43999.0
        "31.999 TL"    -> 31999.0
        "33.499,90₺"   -> 33499.9
        "$1,299.99"    -> 1299.99
        42999.5        -> 42999.5
        None / "N/A"   -> None
    """
    if raw_price is None or (isinstance(raw_price, float) and np.isnan(raw_price)):
        return None
    if isinstance(raw_price, (int, float)):
        val = float(raw_price)
        return val if val > 0 else None

    text = str(raw_price).strip()
    if not text:
        return None

    # Keep digits, dots, and commas only
    cleaned = re.sub(r"[^\d.,]", "", text)
    if not cleaned:
        return None

    # Determine whether ',' or '.' is the decimal separator
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            # Turkish/European style: 43.999,90
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            # US style: 43,999.90
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts) == 2 and len(parts[1]) in (1, 2):
            cleaned = parts[0] + "." + parts[1]
        else:
            cleaned = cleaned.replace(",", "")
    elif "." in cleaned:
        parts = cleaned.split(".")
        # E.g. "31.999" (3 digits after dot -> thousands separator in TR)
        if len(parts[-1]) == 3 and all(len(p) <= 3 for p in parts[1:]):
            cleaned = cleaned.replace(".", "")

    try:
        value = float(cleaned)
        return round(value, 2) if value > 0 else None
    except ValueError:
        return None


def format_price_tl(price: Optional[float]) -> str:
    """Formats a numeric price as Turkish Lira display string (e.g., 43.999,00 TL)."""
    if price is None or pd.isna(price):
        return "Not Available"
    formatted = f"{price:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{formatted} TL"


def parse_rating(raw_rating: Any) -> float:
    """
    Parses a product rating into float (0 < r <= 5.0) or returns np.nan if unavailable.
    Missing ratings are intentionally kept as NaN rather than 0 so average calculations
    remain statistically accurate.
    """
    if raw_rating is None:
        return float("nan")
    if isinstance(raw_rating, (int, float)):
        val = float(raw_rating)
        if np.isnan(val) or val <= 0 or val > 5.0:
            return float("nan")
        return round(val, 2)

    text = str(raw_rating).strip().replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return float("nan")
    val = float(match.group(1))
    if val <= 0 or val > 5.0:
        return float("nan")
    return round(val, 2)


def parse_review_count(raw_reviews: Any) -> Any:
    """
    Parses customer review count into an integer or returns pd.NA if unavailable.
    """
    if raw_reviews is None:
        return pd.NA
    if isinstance(raw_reviews, bool):
        return pd.NA
    if isinstance(raw_reviews, (int, float)):
        if isinstance(raw_reviews, float) and np.isnan(raw_reviews):
            return pd.NA
        val = int(raw_reviews)
        return val if val >= 0 else pd.NA

    text = str(raw_reviews).strip()
    if not text:
        return pd.NA
    # Remove thousands separators inside numbers like "1.250 reviews"
    digits = re.sub(r"[^\d]", "", text)
    if not digits:
        return pd.NA
    return int(digits)


def _describe_missing_fields(row: pd.Series) -> str:
    missing: List[str] = []
    if pd.isna(row["rating"]):
        missing.append("Rating")
    if pd.isna(row["review_count"]):
        missing.append("Reviews")
    if not row["product_url"] or row["product_url"] == "Not Available":
        missing.append("URL")
    return "Complete" if not missing else "Missing: " + ", ".join(missing)


def load_and_process_products(
    json_path: str | Path,
    export_csv: bool = True,
) -> ProcessedDataset:
    """
    Loads the shared JSON contract (`raw_products.json` or `mock_products.json`),
    organizes all products into a clean Pandas DataFrame, handles missing/unavailable
    values appropriately, and calculates verified comparative statistics.
    """
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f"Product data JSON not found: {path.resolve()}")

    with path.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    raw_products: List[Dict[str, Any]] = payload.get("products", [])
    if not raw_products:
        raise ValueError(f"No products found in {path.name}.")

    records: List[Dict[str, Any]] = []
    for item in raw_products:
        name = str(item.get("product_name") or "").strip()
        site = str(item.get("source_site") or "Unknown Site").strip()
        url = str(item.get("product_url") or "").strip()
        price_val = parse_price(item.get("price_raw") if "price_raw" in item else item.get("price"))
        rating_val = parse_rating(item.get("rating"))
        review_val = parse_review_count(item.get("review_count"))

        records.append(
            {
                "source_site": site if site else "Unknown Site",
                "product_name": name if name else "Unnamed Product",
                "price_raw": str(item.get("price_raw") or item.get("price") or "").strip(),
                "price_numeric": price_val,
                "rating": rating_val,
                "review_count": review_val,
                "product_url": url if url.startswith(("http://", "https://")) else "Not Available",
            }
        )

    df = pd.DataFrame(records)
    total_raw = len(df)

    # Enforce proper nullable dtypes
    df["price_numeric"] = pd.to_numeric(df["price_numeric"], errors="coerce")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["review_count"] = pd.array(df["review_count"], dtype="Int64")

    # 1. Remove rows with invalid/missing price (cannot participate in price comparison)
    invalid_price_mask = df["price_numeric"].isna() | (df["price_numeric"] <= 0)
    dropped_invalid_price = int(invalid_price_mask.sum())
    df = df.loc[~invalid_price_mask].copy()

    # 2. Deduplicate by URL (for valid URLs) and by (source_site, product_name)
    before_dedup = len(df)
    df["_norm_name"] = df["product_name"].str.lower().str.replace(r"\s+", " ", regex=True).str.strip()
    df = df.drop_duplicates(subset=["source_site", "_norm_name"], keep="first")
    valid_url_mask = df["product_url"] != "Not Available"
    df_valid_urls = df.loc[valid_url_mask].drop_duplicates(subset=["product_url"], keep="first")
    df_no_urls = df.loc[~valid_url_mask]
    df = pd.concat([df_valid_urls, df_no_urls], ignore_index=True)
    df = df.drop(columns=["_norm_name"])
    duplicates_removed = before_dedup - len(df)

    if df.empty:
        raise ValueError("All product rows were invalid after cleaning (no valid prices).")

    # 3. Sort cleanly by price ascending so comparison table is easy to scan
    df = df.sort_values(by=["price_numeric", "product_name"], ascending=[True, True]).reset_index(drop=True)

    # 4. Add formatted display columns & missing-value audit metadata
    df["price_display"] = df["price_numeric"].apply(format_price_tl)
    df["rating_display"] = df["rating"].apply(
        lambda r: f"{r:.1f} / 5.0" if pd.notna(r) else "Not Available"
    )
    df["review_count_display"] = df["review_count"].apply(
        lambda c: f"{int(c):,}" if pd.notna(c) else "Not Available"
    )
    df["data_status"] = df.apply(_describe_missing_fields, axis=1)
    df["has_missing_data"] = df["data_status"] != "Complete"

    # 5. Identify cheapest, most expensive, and highest-rated products
    cheapest_idx = int(df["price_numeric"].idxmin())
    most_expensive_idx = int(df["price_numeric"].idxmax())

    rated_df = df.dropna(subset=["rating"]).copy()
    if not rated_df.empty:
        rated_df["_review_sort"] = rated_df["review_count"].fillna(-1).astype(int)
        highest_rated_idx = int(
            rated_df.sort_values(
                by=["rating", "_review_sort", "price_numeric"],
                ascending=[False, False, True],
            ).index[0]
        )
    else:
        highest_rated_idx = None

    df["is_cheapest"] = df.index == cheapest_idx
    df["is_highest_rated"] = (df.index == highest_rated_idx) if highest_rated_idx is not None else False

    def _row_summary(idx: Optional[int]) -> Optional[Dict[str, Any]]:
        if idx is None:
            return None
        row = df.loc[idx]
        return {
            "source_site": str(row["source_site"]),
            "product_name": str(row["product_name"]),
            "price_numeric": float(row["price_numeric"]),
            "price_display": str(row["price_display"]),
            "rating": None if pd.isna(row["rating"]) else float(row["rating"]),
            "rating_display": str(row["rating_display"]),
            "review_count": None if pd.isna(row["review_count"]) else int(row["review_count"]),
            "review_count_display": str(row["review_count_display"]),
            "product_url": str(row["product_url"]),
        }

    # Site-by-site breakdown
    site_breakdown: List[Dict[str, Any]] = []
    for site_name, group in df.groupby("source_site", sort=True):
        avg_rating = group["rating"].mean(skipna=True)
        site_breakdown.append(
            {
                "site": str(site_name),
                "product_count": int(len(group)),
                "min_price": format_price_tl(float(group["price_numeric"].min())),
                "avg_price": format_price_tl(float(group["price_numeric"].mean())),
                "max_price": format_price_tl(float(group["price_numeric"].max())),
                "avg_rating": f"{avg_rating:.2f} / 5.0" if pd.notna(avg_rating) else "Not Available",
            }
        )

    avg_rating_overall = df["rating"].mean(skipna=True)
    stats: Dict[str, Any] = {
        "total_raw_records": total_raw,
        "dropped_invalid_price": dropped_invalid_price,
        "duplicates_removed": duplicates_removed,
        "valid_product_count": int(len(df)),
        "sites_count": int(df["source_site"].nunique()),
        "missing_rating_count": int(df["rating"].isna().sum()),
        "missing_review_count": int(df["review_count"].isna().sum()),
        "products_with_missing_fields": int(df["has_missing_data"].sum()),
        "min_price_numeric": float(df["price_numeric"].min()),
        "max_price_numeric": float(df["price_numeric"].max()),
        "avg_price_numeric": round(float(df["price_numeric"].mean()), 2),
        "median_price_numeric": round(float(df["price_numeric"].median()), 2),
        "min_price_display": format_price_tl(float(df["price_numeric"].min())),
        "max_price_display": format_price_tl(float(df["price_numeric"].max())),
        "avg_price_display": format_price_tl(float(df["price_numeric"].mean())),
        "median_price_display": format_price_tl(float(df["price_numeric"].median())),
        "avg_rating_display": f"{avg_rating_overall:.2f} / 5.0" if pd.notna(avg_rating_overall) else "Not Available",
        "cheapest_product": _row_summary(cheapest_idx),
        "most_expensive_product": _row_summary(most_expensive_idx),
        "highest_rated_product": _row_summary(highest_rated_idx),
        "site_breakdown": site_breakdown,
    }

    metadata: Dict[str, Any] = {
        "search_keyword": str(payload.get("search_keyword") or "Unknown Keyword").strip(),
        "collected_at": str(payload.get("collected_at") or "").strip(),
        "sites_searched": payload.get("sites_searched") or sorted(df["source_site"].unique().tolist()),
        "screenshots": payload.get("screenshots") or [],
        "source_json": str(path.resolve()),
    }

    csv_path: Optional[Path] = None
    if export_csv:
        csv_path = path.parent / "processed_products.csv"
        export_cols = [
            "source_site",
            "product_name",
            "price_numeric",
            "price_display",
            "rating",
            "review_count",
            "data_status",
            "product_url",
        ]
        df[export_cols].to_csv(csv_path, index=False, encoding="utf-8-sig")

    return ProcessedDataset(df=df, stats=stats, metadata=metadata, csv_path=csv_path)
