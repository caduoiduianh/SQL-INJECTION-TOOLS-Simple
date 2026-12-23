import numpy as np
import pandas as pd
import pytest

from sqli.evaluate import metrics_at, threshold_by_source
from sqli.train import compare


def test_nguon_khong_co_nhan_0_duoc_bo_qua():
    y = [0, 0, 1, 1]
    s = [0.1, 0.2, 0.9, 0.95]
    src = ["a", "a", "sqli_aug", "sqli_aug"]
    thr = threshold_by_source(y, s, src)
    assert thr == np.nextafter(np.float32(0.2), np.float32(np.inf))


def test_nguon_it_nhan_0_khong_cho_bao_nham():
    y = [0] * 100 + [0, 0]
    s = [i / 1000 for i in range(100)] + [0.3, 0.6]
    src = ["to"] * 100 + ["nho"] * 2
    thr = threshold_by_source(y, s, src)
    assert thr == np.nextafter(np.float32(0.6), np.float32(np.inf))


def test_khong_co_mau_nhan_0_thi_bao_loi():
    with pytest.raises(ValueError):
        threshold_by_source([1, 1], [0.5, 0.6], ["a", "a"])


def test_diem_float32_trung_nguong_khop_giua_bao_cao_va_app():
    # 2 mẫu trùng đúng điểm biên: app so trực tiếp float32 với ngưỡng, báo cáo đổi sang float64.
    s = np.array([0.05] * 98 + [0.123456789] * 2 + [0.2, 0.9], dtype=np.float32)
    y = np.array([0] * 101 + [1])
    thr = threshold_by_source(y, s, ["a"] * len(y))
    assert metrics_at(y, s, thr)["fp"] == int((s[y == 0] >= thr).sum()) == 1


def test_compare_ghi_hang_validation(tmp_path, monkeypatch):
    va = pd.DataFrame({"request": ["a", "b"], "label": [0, 1], "source": ["x", "x"]})
    monkeypatch.setattr("sqli.train.load_split", lambda _: (va, va, va))
    monkeypatch.setattr("sqli.train.load_external", lambda _: None)
    res = compare("unused", ["A"], [], str(tmp_path / "out.csv"), only_baseline=True)
    assert res["split"].iloc[0] == "val"
    assert "test" in set(res["split"])
