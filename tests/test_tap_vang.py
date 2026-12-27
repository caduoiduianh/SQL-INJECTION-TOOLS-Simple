import importlib.util
from pathlib import Path

import pytest

from sqlidata.adapters.httpparams import embed
from sqlidata.rawhttp import parse_raw
from sqlidata.schema import Sample, write_jsonl

spec = importlib.util.spec_from_file_location("tap_vang", Path(__file__).parents[1] / "scripts" / "tap_vang.py")
tv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tv)


def mau(v, label, i=0):
    return Sample(source="hardneg" if label == 0 else "httpparams", label=label, group_id=f"g{i}", split="test",
                  **parse_raw(embed(v)))


@pytest.mark.parametrize("v,label,nhom", [
    ("O'Brien", 0, "binh_thuong_kho"), ("ao khoac", 0, None), ("1' order by 5--", 1, "ca_bien"),
    ("1 union/**/select char(75),char(80),char(90) from t", 1, "lam_roi")])
def test_nhom_mau(v, label, nhom):
    assert tv.nhom_mau(mau(v, label)) == nhom


def test_lay_mau_tat_dinh_va_khong_lap_cum(tmp_path):
    ds = [mau(f"O'Brien {i}", 0, i // 2) for i in range(40)] + [mau(f"{i}' order by 5--", 1, 100 + i) for i in range(20)]
    write_jsonl(ds, tmp_path / "t.jsonl")
    a, b = tv.lay_mau(tmp_path / "t.jsonl"), tv.lay_mau(tmp_path / "t.jsonl")
    assert [s.id for _, s in a] == [s.id for _, s in b]
    cum = [s.group_id for _, s in a]
    assert len(cum) == len(set(cum)) == 40
    assert 13 <= len(tv.bo_cheo(a)) <= 15


def test_man_hinh_khong_lo_nhan_va_nguon():
    t = tv.hien_request(mau("a%2527 OR 1=1", 1))
    assert not any(x in t for x in ("httpparams", "lab.local", "Mozilla", "g0"))
    assert "\x1b" not in tv.hien_request(mau("x\x1b[2J", 1))


def test_kappa():
    assert tv.kappa(["a", "b"] * 5, ["a", "b"] * 5) == 1
    assert tv.kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == pytest.approx(0)


def test_ghi_doc_nhan(tmp_path):
    ds = {2: {"stt": 2, "id": "x", "nhan": "sqli", "ghi_chu": "có dấu, phẩy"}}
    tv.ghi_nhan(tmp_path / "a.csv", ds)
    assert tv.doc_nhan(tmp_path / "a.csv")[2]["ghi_chu"] == "có dấu, phẩy"
