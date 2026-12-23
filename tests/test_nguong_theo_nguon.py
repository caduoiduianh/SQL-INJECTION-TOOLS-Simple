import numpy as np
import pytest

from sqli.evaluate import threshold_by_source


def test_nguon_khong_co_nhan_0_duoc_bo_qua():
    y = [0, 0, 1, 1]
    s = [0.1, 0.2, 0.9, 0.95]
    src = ["a", "a", "sqli_aug", "sqli_aug"]
    thr = threshold_by_source(y, s, src)
    assert thr == np.nextafter(0.2, np.inf)


def test_nguon_it_nhan_0_khong_cho_bao_nham():
    y = [0] * 100 + [0, 0]
    s = [i / 1000 for i in range(100)] + [0.3, 0.6]
    src = ["to"] * 100 + ["nho"] * 2
    thr = threshold_by_source(y, s, src)
    assert thr == np.nextafter(0.6, np.inf)


def test_khong_co_mau_nhan_0_thi_bao_loi():
    with pytest.raises(ValueError):
        threshold_by_source([1, 1], [0.5, 0.6], ["a", "a"])