"""API'siz (elle ChatGPT) mod testleri: prompt üretimi + JSON yanıtı yükleme/doğrulama."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
import main as app
from analytics.ai_analyzer import (
    build_deterministic_fallback_analysis,
    build_manual_prompt,
    load_manual_ai_analysis,
)
from analytics.data_processor import load_and_process_products


@pytest.fixture()
def ds():
    return load_and_process_products(config.MOCK_JSON, export_csv=False)


def _fake_chatgpt_answer(ds):
    a = build_deterministic_fallback_analysis("Gaming Laptop", ds.df, ds.stats)
    for k in ("analysis_engine", "is_live_ai"):
        a.pop(k, None)
    return a


def test_prompt_contains_instruction_and_all_products(ds):
    text = build_manual_prompt("Gaming Laptop", ds.df, ds.stats)
    assert "JSON" in text and "=== VERİ (JSON) ===" in text
    assert text.count('"data_status"') == len(ds.df)


def test_loads_fenced_json_and_labels_as_manual(ds, tmp_path):
    f = tmp_path / "r.json"
    f.write_text("İşte analiz:\n```json\n" + json.dumps(_fake_chatgpt_answer(ds), ensure_ascii=False) + "\n```\nBitti.", encoding="utf-8")
    ai = load_manual_ai_analysis(f, ds.df)
    assert "elle kopyaland" in ai["analysis_engine"] and len(ai["recommended_products"]) == 3
    assert ai["consistency_warnings"] == []


def test_invented_product_is_flagged(ds, tmp_path):
    a = _fake_chatgpt_answer(ds)
    a["recommended_products"][0]["name"] = "Uydurma Süper Laptop X9000 Ultra Pro"
    f = tmp_path / "r.json"
    f.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
    assert any("Uydurma" in w for w in load_manual_ai_analysis(f, ds.df)["consistency_warnings"])


def test_incomplete_json_is_rejected(ds, tmp_path):
    f = tmp_path / "r.json"
    f.write_text('{"cheapest_product": {}}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_manual_ai_analysis(f, ds.df)


def test_main_write_prompt_then_ai_json(monkeypatch, tmp_path, capsys, ds):
    (tmp_path / "data").mkdir()
    local_mock = tmp_path / "data" / "mock_products.json"
    local_mock.write_text(config.MOCK_JSON.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(app, "BASE_DIR", tmp_path)
    base = ["main.py", "--query", "Gaming Laptop", "--input-json", str(local_mock), "--no-pdf"]
    monkeypatch.setattr(sys, "argv", base + ["--write-prompt"])
    assert app.main() == 0
    assert (tmp_path / "data" / "ai_prompt.txt").exists()
    (tmp_path / "data" / "ai_response.json").write_text(json.dumps(_fake_chatgpt_answer(ds), ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", base + ["--ai-json", str(tmp_path / "data" / "ai_response.json")])
    assert app.main() == 0
    html = (tmp_path / "output" / "comparison_report.html").read_text(encoding="utf-8")
    assert "elle kopyaland" in html and "Offline Deterministic" not in html
