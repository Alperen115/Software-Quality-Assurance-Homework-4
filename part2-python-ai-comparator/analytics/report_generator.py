"""
Requirement 6 & Optional PDF Export — Automated Report Generator (Alperen):
Produces a clean 5-section HTML comparison report using Jinja2 and optionally
exports it to a print-ready A4 PDF using locally installed Edge/Chrome headless.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape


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

    rendered_html = template.render(
        keyword=keyword,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        sites_searched=metadata.get("sites_searched", []),
        stats=stats,
        products=df.to_dict(orient="records"),
        ai=ai_analysis,
    )
    html_path.write_text(rendered_html, encoding="utf-8")

    generated_pdf: Optional[Path] = None
    if export_pdf:
        generated_pdf = export_html_to_pdf(html_path, pdf_path)

    return html_path, generated_pdf
