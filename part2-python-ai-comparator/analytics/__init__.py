"""
Part 2 — Analytics, AI Evaluation, and Automated Report Generation Package (Alperen).
Covers Homework 4 Part 2 Requirements 4, 5, 6, and Optional PDF Export.
"""

from .data_processor import ProcessedDataset, load_and_process_products
from .ai_analyzer import analyze_products_with_ai, build_deterministic_fallback_analysis
from .report_generator import generate_comparison_report

__all__ = [
    "ProcessedDataset",
    "load_and_process_products",
    "analyze_products_with_ai",
    "build_deterministic_fallback_analysis",
    "generate_comparison_report",
]
