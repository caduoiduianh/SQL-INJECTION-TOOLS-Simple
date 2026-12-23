"""Kiểm thử script scripts/cham_stress.py trên 20 dòng giả, không dùng dữ liệu thật."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cham_stress import evaluate_stress  # noqa: E402
from sqli.model_io import Detector  # noqa: E402


def _make_fake_df() -> pd.DataFrame:
    rows = []
    # 10 benign: 4 thuong, 3 ten_dau_nhay, 3 ma_sql_hop_le
    for i in range(4):
        rows.append((f"GET /tim-kiem?q=ao+so+mi+{i} HTTP/1.1\nHost: shop-test.local", 0, "fake", "thuong", "vi_tri=get"))
    for i in range(3):
        rows.append((f"GET /tim-kiem?q=O%27Brien+{i} HTTP/1.1\nHost: shop-test.local", 0, "fake", "ten_dau_nhay", "vi_tri=get"))
    for i in range(3):
        rows.append((f"POST /hoi-dap HTTP/1.1\nHost: truong-demo.local\n\nnoi_dung=SELECT * FROM sv WHERE id={i}", 0, "fake", "ma_sql_hop_le", "vi_tri=form"))
    # 10 SQLi: 5 union, 5 time
    for i in range(5):
        rows.append((f"GET /san-pham?id={i}%27+UNION+SELECT+1,2-- HTTP/1.1\nHost: shop-test.local", 1, "fake", "union", "vi_tri=get"))
    for i in range(5):
        rows.append((f"GET /don-hang?id={i}%27+AND+SLEEP(5)-- HTTP/1.1\nHost: shop-test.local", 1, "fake", "time", "vi_tri=get"))
    assert len(rows) == 20
    return pd.DataFrame(rows, columns=["request", "label", "source", "nhom", "bien_the"])


def test_evaluate_stress_20_fake_rows(tmp_path):
    df = _make_fake_df()
    det = Detector(pipeline=None, threshold=0.4, name="baseline-fake")
    md = evaluate_stress(df, det, thr_model=det.threshold, batch_size=7, data_label="fake_20.csv")

    assert "**Commit:**" in md
    assert "Toàn bộ (20)" in md
    assert "Không gồm `ma_sql_hop_le` (17)" in md
    assert "| `union` | 5 |" in md
    assert "| `time` | 5 |" in md
    assert "| `thuong` | 4 |" in md
    assert "| `ma_sql_hop_le` | 3 |" in md
    assert "## 5. Recall theo `vi_tri` (nhãn 1)" in md
    assert "## 6. FPR theo `vi_tri` (nhãn 0)" in md
    assert "| `get` | 10 |" in md
    assert "| `form` | 3 |" in md
    assert "0.4000" in md and "0.5000" in md

    out_md = tmp_path / "stress_fake.md"
    out_md.write_text(md, encoding="utf-8")
    assert out_md.exists() and out_md.read_text(encoding="utf-8") == md
