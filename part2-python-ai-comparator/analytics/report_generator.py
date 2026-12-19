"""Gereksinim 6 (+ opsiyonel PDF) — Jinja2 ile 5 bölümlü HTML rapor ve Chrome/Edge ile PDF."""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pandas as pd
from jinja2 import Environment, select_autoescape

import config

log = logging.getLogger("report_generator")

TEMPLATE = """<!DOCTYPE html>
<html lang="tr"><head><meta charset="UTF-8"><title>Ürün Karşılaştırma Raporu — {{ keyword }}</title>
<style>
 body{font-family:'Segoe UI',Arial,sans-serif;margin:0;color:#1d2733;background:#f4f6f9}
 .wrap{max-width:1100px;margin:0 auto;padding:28px}
 header{background:#1f3a5f;color:#fff;padding:26px 28px;border-radius:12px}
 header h1{margin:0 0 6px;font-size:26px}
 section{background:#fff;border-radius:12px;padding:22px 26px;margin-top:22px;box-shadow:0 2px 8px rgba(0,0,0,.06)}
 h2{margin-top:0;color:#1f3a5f;border-bottom:2px solid #e3e8ef;padding-bottom:8px;font-size:19px}
 table{border-collapse:collapse;width:100%;font-size:13px}
 th{background:#1f3a5f;color:#fff;text-align:left;padding:8px}
 td{border-bottom:1px solid #e3e8ef;padding:7px 8px;vertical-align:top}
 .cards{display:flex;gap:14px;flex-wrap:wrap}
 .card{flex:1;min-width:200px;background:#f4f6f9;border-radius:10px;padding:14px}
 .card b{display:block;font-size:20px;color:#1f3a5f}
 .badge{display:inline-block;padding:2px 8px;border-radius:10px;font-size:11px;color:#fff;margin-left:4px}
 .b-cheap{background:#2e7d32}.b-top{background:#f57c00}
 .na{color:#888;font-style:italic}
 .src{font-size:12px;color:#666}.warn{background:#fff4e5;border-left:4px solid #f57c00;padding:8px 12px;margin:10px 0;font-size:13px}
 .rec{border:1px solid #e3e8ef;border-radius:10px;padding:12px 14px;margin-bottom:10px}
 a{color:#1565c0;word-break:break-all}
 @media print{body{background:#fff}section{box-shadow:none}.rec,.card,tr{break-inside:avoid}}
</style></head><body><div class="wrap">

<header><h1>Ürün Karşılaştırma Raporu</h1>
<div>Otomatik üretildi: {{ generated }} · Yapay zekâ kaynağı: {{ ai.source }}</div></header>

<section><h2>1. Arama Kelimesi</h2>
 <p><b>Aranan ürün / kategori:</b> “{{ keyword }}”</p>
 <p><b>Veri toplama zamanı:</b> {{ meta.collected_at or '—' }}</p>
 <p><b>Taranan siteler ({{ meta.sites_searched|length if meta.sites_searched else stats.per_site|length }}):</b>
    {{ (meta.sites_searched or stats.per_site.keys()|list)|join(', ') }}</p>
 <p><b>Toplam ürün:</b> {{ meta.raw_count }} ham kayıt → {{ stats.count }} temiz ürün
    ({{ meta.dropped_duplicates }} mükerrer, {{ meta.dropped_invalid_price }} geçersiz fiyatlı kayıt çıkarıldı)</p></section>

<section><h2>2. Toplanan Ürün Bilgileri</h2>
 <div class="cards">
  {% for site, n in stats.per_site.items() %}<div class="card">{{ site }}<b>{{ n }} ürün</b></div>{% endfor %}
  <div class="card">En düşük fiyat<b>{{ fmt(stats.price_min) }}</b></div>
  <div class="card">Ortalama fiyat<b>{{ fmt(stats.price_mean) }}</b></div>
  <div class="card">Medyan fiyat<b>{{ fmt(stats.price_median) }}</b></div>
  <div class="card">En yüksek fiyat<b>{{ fmt(stats.price_max) }}</b></div>
 </div>
 <p>Eksik veri: <b>{{ stats.missing_rating }}</b> üründe puan, <b>{{ stats.missing_reviews }}</b> üründe yorum sayısı bulunamadı.
 Eksik puanlar 0 sayılmamış, ortalamalara dahil edilmemiştir.</p>
 {% if meta.screenshots %}<p class="src">Selenium ekran görüntüleri: {{ meta.screenshots|join(', ') }}</p>{% endif %}</section>

<section><h2>3. Ürün Karşılaştırma Tablosu</h2>
<table><tr><th>#</th><th>Site</th><th>Ürün</th><th>Fiyat</th><th>Puan</th><th>Yorum</th><th>URL</th></tr>
{% for r in rows %}<tr>
 <td>{{ loop.index }}</td><td>{{ r.source_site }}</td>
 <td>{{ r.product_name }}{% if r.is_cheapest %}<span class="badge b-cheap">En Ucuz</span>{% endif %}{% if r.is_top %}<span class="badge b-top">En Yüksek Puanlı</span>{% endif %}</td>
 <td>{{ r.price_display }}</td>
 <td>{% if r.rating_ok %}{{ r.rating }}{% else %}<span class="na">Değerlendirme Yok</span>{% endif %}</td>
 <td>{% if r.reviews_ok %}{{ r.review_count }}{% else %}<span class="na">Belirtilmemiş</span>{% endif %}</td>
 <td><a href="{{ r.product_url }}">bağlantı</a></td></tr>{% endfor %}
</table></section>

<section><h2>4. Yapay Zekâ Önerileri</h2>
 <p class="src">Kaynak: {{ ai.source }}</p>
 {% for w in ai.consistency_warnings %}<div class="warn">⚠ {{ w }}</div>{% endfor %}
 <h3>En ucuz ürün</h3>
 <p><b>{{ ai.cheapest_product.name }}</b> — {{ ai.cheapest_product.site }} — {{ ai.cheapest_product.price }}<br>{{ ai.cheapest_product.comment }}</p>
 <h3>En yüksek puanlı ürün</h3>
 <p><b>{{ ai.highest_rated_product.name }}</b> — {{ ai.highest_rated_product.site }} — Puan: {{ ai.highest_rated_product.rating }}
    (Yorum: {{ ai.highest_rated_product.reviews }})<br>{{ ai.highest_rated_product.comment }}</p>
 <h3>Fiyat ve müşteri puanı karşılaştırması</h3><p>{{ ai.price_vs_rating_comparison }}</p>
 <h3>Gerekçeli 3 ürün önerisi</h3>
 {% for rec in ai.top_3_recommendations %}<div class="rec"><b>{{ rec.rank }}. {{ rec.category }}</b><br>
  {{ rec.name }} — {{ rec.site }} — {{ rec.price }}<br><span>{{ rec.reason }}</span></div>{% endfor %}
</section>

<section><h2>5. Genel Sonuç</h2><p>{{ ai.final_conclusion }}</p></section>
</div></body></html>"""


def _fmt(v: float) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " TL"


def build_html(keyword: str, df: pd.DataFrame, stats: dict, ai_result: dict, meta: dict) -> Path:
    cheapest_url = stats["cheapest"]["url"] if stats["cheapest"] else None
    top_url = stats["highest_rated"]["url"] if stats["highest_rated"] else None
    rows = []
    for _, r in df.sort_values("price_numeric").iterrows():
        rows.append({
            "source_site": r["source_site"], "product_name": r["product_name"], "price_display": r["price_display"],
            "rating": r["rating"], "rating_ok": not pd.isna(r["rating"]),
            "review_count": None if pd.isna(r["review_count"]) else int(r["review_count"]),
            "reviews_ok": not pd.isna(r["review_count"]), "product_url": r["product_url"],
            "is_cheapest": r["product_url"] == cheapest_url, "is_top": r["product_url"] == top_url})
    env = Environment(autoescape=select_autoescape(["html"]))
    tpl = env.from_string(TEMPLATE)
    html = tpl.render(keyword=keyword, rows=rows, stats=stats, ai=ai_result, meta=meta, fmt=_fmt,
                      generated=datetime.now().strftime("%d.%m.%Y %H:%M"))
    out = config.OUTPUT_DIR / "comparison_report.html"
    out.write_text(html, encoding="utf-8")
    return out


def _find_browser() -> str | None:
    """PDF için kurulu Chrome/Edge'i bulur (sabit sürücü yolu yok; PATH + standart konumlar)."""
    for name in ("google-chrome", "chrome", "chromium", "chromium-browser", "msedge", "microsoft-edge"):
        p = shutil.which(name)
        if p:
            return p
    candidates = []
    for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            candidates += [Path(base) / "Google/Chrome/Application/chrome.exe",
                           Path(base) / "Microsoft/Edge/Application/msedge.exe"]
    candidates += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                   Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    return next((str(c) for c in candidates if c.exists()), None)


def html_to_pdf(html_path: Path) -> Path | None:
    browser = _find_browser()
    pdf_path = html_path.with_suffix(".pdf")
    if not browser:
        log.warning("Chrome/Edge bulunamadı: PDF üretilemedi, HTML korundu.")
        return None
    base = [browser, "--disable-gpu", "--no-sandbox", f"--print-to-pdf={pdf_path}", "--no-pdf-header-footer",
            html_path.resolve().as_uri()]
    for headless_flag in ("--headless=new", "--headless"):
        try:
            subprocess.run([base[0], headless_flag, *base[1:]], check=True, timeout=60,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if pdf_path.exists() and pdf_path.stat().st_size > 0:
                return pdf_path
        except Exception as e:
            log.warning("PDF dönüşümü (%s) başarısız: %s", headless_flag, e)
    return None


def build_all(keyword, df, stats, ai_result, meta) -> tuple[Path, Path | None]:
    html_p = build_html(keyword, df, stats, ai_result, meta)
    pdf_p = html_to_pdf(html_p)
    return html_p, pdf_p
