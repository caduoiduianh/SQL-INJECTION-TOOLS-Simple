"""Biểu đồ #11: chỉ nhận kết quả validation, đủ 16 cấu hình × 5 seed."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ve_so_sanh as vs  # noqa: E402


def test_doc_du_cau_hinh():
    d = vs.doc()
    assert len(d) == 80 and set(d["split"]) == {"val"}


def test_tu_choi_test(tmp_path, monkeypatch):
    for i, f in enumerate(vs.NGUON):
        d = pd.read_csv(vs.RESULTS / f)
        if i == 0:
            d.loc[0, "split"] = "test"
        d.to_csv(tmp_path / f, index=False)
    monkeypatch.setattr(vs, "RESULTS", tmp_path)
    with pytest.raises(ValueError):
        vs.doc()
