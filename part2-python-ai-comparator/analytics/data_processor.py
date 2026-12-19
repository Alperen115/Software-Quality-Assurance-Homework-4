"""Gereksinim 4 — Pandas DataFrame yapılandırma, Türkçe fiyat normalizasyonu, eksik veri yönetimi."""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("data_processor")

COLUMNS = ["source_site", "product_name", "price_numeric", "price_display",
           "rating", "review_count", "product_url", "data_completeness"]

_NUM = re.compile(r"\d[\d.,]*")


def parse_price(raw) -> float:
    """'42.999,90 TL', '36.499₺', '42999.50', '54,999.00' -> float. Çözülemezse np.nan döner."""
    if raw is None:
        return np.nan
    if isinstance(raw, (int, float)):
        return float(raw)
    m = _NUM.search(str(raw).replace("\u00a0", " "))
    if not m:
        return np.nan
    s = m.group()
    last_dot, last_comma = s.rfind("."), s.rfind(",")
    if last_dot >= 0 and last_comma >= 0:
        s = s.replace(".", "").replace(",", ".") if last_comma > last_dot else s.replace(",", "")
    elif last_comma >= 0:
        s = s.replace(",", "") if len(s) - last_comma - 1 == 3 else s.replace(",", ".")
    elif last_dot >= 0 and len(s) - last_dot - 1 == 3:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return np.nan


def format_tl(value: float) -> str:
    """42999.9 -> '42.999,90 TL'"""
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " TL"


def _completeness(row) -> str:
    missing = []
    if pd.isna(row["rating"]):
        missing.append("puan")
    if pd.isna(row["review_count"]):
        missing.append("yorum")
    return "Tam" if not missing else "Eksik: " + ", ".join(missing)


def load_and_clean(json_path) -> tuple[pd.DataFrame, dict, dict]:
    """raw_products.json -> (temiz DataFrame, istatistik sözlüğü, meta sözlüğü)."""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    meta = {k: data.get(k) for k in ("search_keyword", "collected_at", "sites_searched", "screenshots")}
    rows = data.get("products", [])
    meta["raw_count"] = len(rows)

    df = pd.DataFrame(rows)
    for col in ("source_site", "product_name", "price_raw", "rating", "review_count", "product_url"):
        if col not in df.columns:
            df[col] = None

    df["price_numeric"] = df["price_raw"].map(parse_price)

    # Bozuk / geçersiz fiyatlı kayıtlar: logla ve analiz dışı bırak
    bad = df[df["price_numeric"].isna() | (df["price_numeric"] <= 0)]
    for _, r in bad.iterrows():
        log.warning("Geçersiz fiyat nedeniyle atlandı: %s | %s | %r", r["source_site"], r["product_name"], r["price_raw"])
    meta["dropped_invalid_price"] = int(len(bad))
    df = df.drop(bad.index)

    # Mükerrer kayıtlar: aynı URL veya aynı (site + ürün adı)
    before = len(df)
    df = df.drop_duplicates(subset=["product_url"]).drop_duplicates(subset=["source_site", "product_name"])
    meta["dropped_duplicates"] = before - len(df)

    # Eksik değerler: rating -> np.nan (ASLA 0 değil), review_count -> nullable Int64 (pd.NA)
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").astype(float)
    df["review_count"] = pd.to_numeric(df["review_count"], errors="coerce").round().astype("Int64")

    df["price_display"] = df["price_numeric"].map(format_tl)
    df["data_completeness"] = df.apply(_completeness, axis=1)
    df = df[COLUMNS].reset_index(drop=True)

    stats = compute_stats(df)
    meta["clean_count"] = int(len(df))
    return df, stats, meta


def compute_stats(df: pd.DataFrame) -> dict:
    """AI'ya bağlam + rapora doğrulama tablosu."""
    cheapest = df.loc[df["price_numeric"].idxmin()]
    ranked = df.sort_values(["rating", "review_count"], ascending=False, na_position="last")
    best = ranked.iloc[0] if ranked["rating"].notna().any() else None

    def _rec(r):
        return None if r is None else {
            "name": r["product_name"], "site": r["source_site"], "price": float(r["price_numeric"]),
            "price_display": r["price_display"],
            "rating": None if pd.isna(r["rating"]) else float(r["rating"]),
            "reviews": None if pd.isna(r["review_count"]) else int(r["review_count"]),
            "url": r["product_url"]}

    return {
        "count": int(len(df)),
        "price_min": float(df["price_numeric"].min()),
        "price_max": float(df["price_numeric"].max()),
        "price_mean": float(df["price_numeric"].mean()),
        "price_median": float(df["price_numeric"].median()),
        "avg_rating": None if df["rating"].isna().all() else float(df["rating"].mean()),
        "missing_rating": int(df["rating"].isna().sum()),
        "missing_reviews": int(df["review_count"].isna().sum()),
        "per_site": {k: int(v) for k, v in df["source_site"].value_counts().items()},
        "cheapest": _rec(cheapest),
        "highest_rated": _rec(best),
    }
