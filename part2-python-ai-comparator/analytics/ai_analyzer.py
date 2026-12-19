"""Gereksinim 5 — ChatGPT / OpenAI API ile 4 maddelik yapılandırılmış analiz.
API anahtarı SADECE .env'den okunur (kaynak koda gömülmez)."""
from __future__ import annotations

import json
import logging
import os
import time

import pandas as pd

from analytics.data_processor import format_tl

log = logging.getLogger("ai_analyzer")

SYSTEM_PROMPT = """Sen uzman bir e-ticaret ürün analisti ve tüketici danışmanısın.
Sana verilen ürün listesini SADECE sağlanan verilere dayanarak analiz et; asla yeni ürün uydurma.
Puanı veya yorum sayısı null olan ürünlerde bunu açıkça belirt; null'ı 0 sayma.
Yanıtını kesinlikle aşağıdaki JSON şemasında Türkçe olarak döndür:
{
  "cheapest_product": {"name": "...", "site": "...", "price": "...", "comment": "..."},
  "highest_rated_product": {"name": "...", "site": "...", "rating": "...", "reviews": "...", "comment": "..."},
  "price_vs_rating_comparison": "Fiyat ve müşteri puanı dengesini özetleyen detaylı paragraf...",
  "top_3_recommendations": [
    {"rank": 1, "category": "En İyi Fiyat/Performans", "name": "...", "site": "...", "price": "...", "reason": "..."},
    {"rank": 2, "category": "En Bütçe Dostu", "name": "...", "site": "...", "price": "...", "reason": "..."},
    {"rank": 3, "category": "En Yüksek Güven/Kalite", "name": "...", "site": "...", "price": "...", "reason": "..."}
  ],
  "final_conclusion": "Satın alma kararı için net ve özet kapanış değerlendirmesi..."
}"""

REQUIRED_KEYS = ["cheapest_product", "highest_rated_product", "price_vs_rating_comparison",
                 "top_3_recommendations", "final_conclusion"]


def _table_for_prompt(df: pd.DataFrame) -> list[dict]:
    out = []
    for _, r in df.iterrows():
        out.append({"site": r["source_site"], "name": r["product_name"], "price_tl": float(r["price_numeric"]),
                    "rating": None if pd.isna(r["rating"]) else float(r["rating"]),
                    "review_count": None if pd.isna(r["review_count"]) else int(r["review_count"])})
    return out


def validate(result: dict) -> None:
    missing = [k for k in REQUIRED_KEYS if k not in result]
    if missing:
        raise ValueError(f"AI yanıtında eksik alanlar: {missing}")
    if not isinstance(result["top_3_recommendations"], list) or len(result["top_3_recommendations"]) < 3:
        raise ValueError("AI yanıtında 3 öneri yok")


def consistency_check(result: dict, stats: dict) -> list[str]:
    """AI'nın bildirdiği en ucuz / en yüksek puanlı ürünü Pandas sonuçlarıyla karşılaştırır."""
    warnings = []
    ch = stats["cheapest"]
    if ch and ch["name"].strip().lower() not in str(result["cheapest_product"].get("name", "")).strip().lower():
        warnings.append(f"AI'nın en ucuz ürünü Pandas sonucuyla uyuşmuyor (beklenen: {ch['name']}).")
    hr = stats["highest_rated"]
    if hr and hr["name"].strip().lower() not in str(result["highest_rated_product"].get("name", "")).strip().lower():
        warnings.append(f"AI'nın en yüksek puanlı ürünü Pandas sonucuyla uyuşmuyor (beklenen: {hr['name']}).")
    return warnings


def analyze_with_ai(df: pd.DataFrame, stats: dict, keyword: str = "", force_local: bool = False) -> dict:
    """OpenAI çağrısı yapar. Anahtar yok / ağ hatası varsa, YEREL yedek analiz üretir ve
    sonucun 'source' alanında bunu açıkça belirtir (ChatGPT çıktısı gibi sunulmaz)."""
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY", "")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    if force_local or not api_key or "BURAYA" in api_key:
        reason = "--no-ai verildi" if force_local else "OPENAI_API_KEY tanımlı değil"
        log.warning("OpenAI kullanılmıyor (%s) -> yerel yedek analiz.", reason)
        return local_fallback(df, stats, reason)

    from openai import OpenAI
    client = OpenAI(api_key=api_key, timeout=30)
    user_msg = ("Arama kelimesi: " + keyword + "\nÖn hesaplanan istatistikler (doğrulama için): "
                + json.dumps({k: stats[k] for k in ("price_min", "price_max", "price_mean", "price_median")}, ensure_ascii=False)
                + "\nÜrünler (JSON):\n" + json.dumps(_table_for_prompt(df), ensure_ascii=False))

    last_err = None
    for attempt in range(1, 4):   # ilk deneme + 2 yeniden deneme
        try:
            log.info("OpenAI (%s) çağrısı, deneme %d/3", model, attempt)
            resp = client.chat.completions.create(
                model=model, temperature=0.2, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}])
            result = json.loads(resp.choices[0].message.content)
            validate(result)
            result["source"] = f"OpenAI {model}"
            result["consistency_warnings"] = consistency_check(result, stats)
            for w in result["consistency_warnings"]:
                log.warning(w)
            return result
        except Exception as e:  # ağ, kota, JSON, şema
            last_err = e
            log.warning("OpenAI hatası: %s", e)
            time.sleep(2 * attempt)
    log.error("OpenAI 3 denemede de başarısız (%s) -> yerel yedek analiz.", last_err)
    return local_fallback(df, stats, f"OpenAI hatası: {last_err}")


def local_fallback(df: pd.DataFrame, stats: dict, reason: str) -> dict:
    """ChatGPT YOKKEN çalışan, kural tabanlı yedek (canlı demo B planı)."""
    ch, hr = stats["cheapest"], stats["highest_rated"]
    d = df.copy()
    d["value"] = d["rating"] / d["price_numeric"] * 10000          # NaN rating -> NaN (sıralamada sona)
    by_value = d.sort_values("value", ascending=False, na_position="last").iloc[0]
    by_price = d.sort_values("price_numeric").iloc[0]
    trust = d.assign(rc=d["review_count"].astype(float)).sort_values(["rating", "rc"], ascending=False, na_position="last").iloc[0]

    def rec(rank, cat, r, why):
        return {"rank": rank, "category": cat, "name": r["product_name"], "site": r["source_site"],
                "price": r["price_display"], "reason": why}

    return {
        "source": f"YEREL YEDEK ANALİZ (ChatGPT kullanılamadı: {reason})",
        "cheapest_product": {"name": ch["name"], "site": ch["site"], "price": format_tl(ch["price"]),
                             "comment": "Listedeki en düşük fiyatlı üründür."},
        "highest_rated_product": {"name": hr["name"], "site": hr["site"], "rating": str(hr["rating"]),
                                  "reviews": str(hr["reviews"]) if hr["reviews"] is not None else "Belirtilmemiş",
                                  "comment": "Puan eşitliğinde yorum sayısı yüksek olan öne alınmıştır."},
        "price_vs_rating_comparison": (
            f"{stats['count']} ürün için fiyat aralığı {format_tl(stats['price_min'])} – {format_tl(stats['price_max'])}, "
            f"ortalama {format_tl(stats['price_mean'])}. Ortalama puan "
            f"{stats['avg_rating']:.2f}" + (f" ({stats['missing_rating']} üründe puan yok, hesaba katılmadı)." if stats['missing_rating'] else ".")),
        "top_3_recommendations": [
            rec(1, "En İyi Fiyat/Performans", by_value, "Puan / fiyat oranı en yüksek üründür."),
            rec(2, "En Bütçe Dostu", by_price, "En düşük fiyatlı seçenektir."),
            rec(3, "En Yüksek Güven/Kalite", trust, "En yüksek puana sahiptir; eşitlikte yorum sayısı belirleyicidir."),
        ],
        "final_conclusion": (f"Bütçe öncelikliyse {by_price['product_name']} ({by_price['source_site']}), "
                             f"kalite/güven öncelikliyse {trust['product_name']} ({trust['source_site']}) tercih edilebilir."),
        "consistency_warnings": [],
    }
