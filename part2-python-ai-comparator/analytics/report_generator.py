"""
Requirement 6 & Optional PDF Export — Automated Report Generator (Alperen):
Produces a clean 5-section HTML comparison report using Jinja2 and optionally
exports it to a print-ready A4 PDF using locally installed Edge/Chrome headless.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape


PIE_PALETTE = ["#2563EB", "#059669", "#D97706", "#7C3AED", "#DC2626", "#0891B2"]


def _format_compact_tl(val: float) -> str:
    """Formats a threshold price cleanly without decimals (e.g., 60.000 TL)."""
    return f"{int(round(val)):,}".replace(",", ".") + " TL"


def _nice_round(val: float) -> float:
    if val >= 10000:
        return round(val / 5000.0) * 5000.0
    if val >= 1000:
        return round(val / 500.0) * 500.0
    if val >= 100:
        return round(val / 50.0) * 50.0
    return round(val / 10.0) * 10.0


def _build_pie_chart(title: str, subtitle: str, raw_items: List[Tuple[str, float, str]]) -> Dict[str, Any]:
    """
    Computes exact SVG pie-wedge geometry for a list of (label, value, color) tuples.
    Zero external dependencies; renders crisply in HTML and headless print-to-PDF.
    """
    items = [(lbl, float(val), col) for lbl, val, col in raw_items if val and val > 0]
    total = sum(val for _, val, _ in items)
    cx, cy, radius = 80.0, 80.0, 66.0

    slices: List[Dict[str, Any]] = []
    if total > 0:
        angle = -math.pi / 2.0
        for label, value, color in items:
            frac = value / total
            pct = frac * 100.0
            sweep = frac * 2.0 * math.pi
            end_angle = angle + sweep

            if len(items) == 1:
                path_d = ""
                label_x, label_y = cx, cy
            else:
                x1 = cx + radius * math.cos(angle)
                y1 = cy + radius * math.sin(angle)
                x2 = cx + radius * math.cos(end_angle)
                y2 = cy + radius * math.sin(end_angle)
                large_arc = 1 if sweep > math.pi else 0
                path_d = (
                    f"M {cx:.2f},{cy:.2f} "
                    f"L {x1:.2f},{y1:.2f} "
                    f"A {radius:.2f},{radius:.2f} 0 {large_arc},1 {x2:.2f},{y2:.2f} Z"
                )
                mid = angle + sweep / 2.0
                label_x = cx + (radius * 0.62) * math.cos(mid)
                label_y = cy + (radius * 0.62) * math.sin(mid)

            slices.append(
                {
                    "label": label,
                    "count": int(value) if float(value).is_integer() else round(value, 2),
                    "pct": f"{pct:.1f}%",
                    "pct_short": f"{round(pct)}%",
                    "show_inner_label": frac >= 0.08,
                    "is_full_circle": len(items) == 1,
                    "path_d": path_d,
                    "label_x": f"{label_x:.1f}",
                    "label_y": f"{label_y:.1f}",
                    "color": color,
                }
            )
            angle = end_angle

    return {"title": title, "subtitle": subtitle, "slices": slices, "total": int(total) if float(total).is_integer() else round(total, 2)}


def build_report_pie_charts(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Builds 3 dynamic SVG pie charts for Section 02: Sites, Price Tiers, and Data Completeness."""
    charts: List[Dict[str, Any]] = []

    # 1. Products by E-Commerce Site
    site_counts = df["source_site"].value_counts().sort_index()
    site_items = [
        (str(site), int(cnt), PIE_PALETTE[idx % len(PIE_PALETTE)])
        for idx, (site, cnt) in enumerate(site_counts.items())
    ]
    charts.append(
        _build_pie_chart(
            "Products by E-Commerce Site",
            "Share of collected products per platform",
            site_items,
        )
    )

    # 2. Price Tier Distribution (dynamic rounded thresholds for any product category)
    prices = df["price_numeric"].dropna()
    if len(prices) > 0:
        min_p, max_p = float(prices.min()), float(prices.max())
        if max_p - min_p < 1.0:
            tier_items = [(f"Single Price ({_format_compact_tl(min_p)})", int(len(prices)), "#2563EB")]
        else:
            low_cut = _nice_round(float(prices.quantile(0.35)))
            high_cut = _nice_round(float(prices.quantile(0.75)))
            if not (min_p < low_cut < high_cut < max_p):
                low_cut = round(min_p + (max_p - min_p) / 3.0)
                high_cut = round(min_p + 2.0 * (max_p - min_p) / 3.0)
            budget_cnt = int((prices <= low_cut).sum())
            mid_cnt = int(((prices > low_cut) & (prices <= high_cut)).sum())
            prem_cnt = int((prices > high_cut).sum())
            tier_items = [
                (f"Budget (≤ {_format_compact_tl(low_cut)})", budget_cnt, "#059669"),
                (f"Mid-Range ({_format_compact_tl(low_cut)}–{_format_compact_tl(high_cut)})", mid_cnt, "#2563EB"),
                (f"Premium (> {_format_compact_tl(high_cut)})", prem_cnt, "#D97706"),
            ]
        charts.append(
            _build_pie_chart(
                "Price Tier Distribution",
                "Products grouped by price segment",
                tier_items,
            )
        )

    # 3. Pandas Data Completeness (Missing-Value Audit)
    if "data_status" in df.columns:
        status_palette = {
            "Complete": "#059669",
            "Missing: Rating": "#D97706",
            "Missing: Reviews": "#2563EB",
            "Missing: Rating, Reviews": "#DC2626",
        }
        status_counts = df["data_status"].value_counts()
        status_items = [
            (str(st), int(cnt), status_palette.get(str(st), PIE_PALETTE[idx % len(PIE_PALETTE)]))
            for idx, (st, cnt) in enumerate(status_counts.items())
        ]
        charts.append(
            _build_pie_chart(
                "Data Completeness",
                "Pandas missing-value breakdown (NaN / pd.NA)",
                status_items,
            )
        )

    return charts


def _find_chromium_browser() -> Optional[str]:
    """Finds a locally installed Microsoft Edge or Google Chrome binary for PDF rendering."""
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    for binary in ("msedge", "google-chrome", "chromium", "chrome"):
        found = shutil.which(binary)
        if found:
            return found
    return None


def export_html_to_pdf(html_path: Path, pdf_path: Path) -> Optional[Path]:
    """
    Exports an HTML report file to PDF using headless Edge/Chrome `--print-to-pdf`.
    Returns the PDF Path on success, or None if no headless browser is available.
    """
    browser = _find_chromium_browser()
    if not browser:
        return None

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    file_url = html_path.resolve().as_uri()

    with tempfile.TemporaryDirectory(prefix="sqa_pdf_") as profile_dir:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path.resolve()}",
            file_url,
        ]
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
            check=False,
        )
        if result.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 0:
            return pdf_path
    return None


def generate_comparison_report(
    keyword: str,
    df: pd.DataFrame,
    stats: Dict[str, Any],
    ai_analysis: Dict[str, Any],
    metadata: Dict[str, Any],
    output_dir: str | Path = "output",
    export_pdf: bool = True,
) -> Tuple[Path, Optional[Path]]:
    """
    Renders the automated 5-section HTML comparison report and optionally exports PDF.
    """
    templates_dir = Path(__file__).resolve().parent / "templates"
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("report.html.j2")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    html_path = out_dir / "comparison_report.html"
    pdf_path = out_dir / "comparison_report.pdf"

    pie_charts = build_report_pie_charts(df)

    rendered_html = template.render(
        keyword=keyword,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        sites_searched=metadata.get("sites_searched", []),
        stats=stats,
        products=df.to_dict(orient="records"),
        ai=ai_analysis,
        pie_charts=pie_charts,
    )
    html_path.write_text(rendered_html, encoding="utf-8")

    generated_pdf: Optional[Path] = None
    if export_pdf:
        generated_pdf = export_html_to_pdf(html_path, pdf_path)

    return html_path, generated_pdf
