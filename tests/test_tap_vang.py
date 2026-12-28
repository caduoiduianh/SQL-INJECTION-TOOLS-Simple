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


def test_gan_nhay_qua_mau_da_gan(tmp_path, monkeypatch):
    m = [("x", mau(f"a{i}", 0, i)) for i in range(4)]
    ds = {2: {"stt": 2, "id": m[1][1].id, "nhan": "sqli", "ghi_chu": ""}}
    phim = iter("333q")
    monkeypatch.setattr(tv, "phim", lambda: next(phim))
    tv.vong_gan(m, [1, 2, 3, 4], tmp_path / "k.csv", ds)
    assert [ds[i]["nhan"] for i in (1, 2, 3, 4)] == ["binh_thuong", "sqli", "binh_thuong", "binh_thuong"]


@pytest.mark.parametrize("v,co", [
    ("Entrar'INJECTED_PARAM", True), ("'OR'a='a", True), ("AND 1=1", True), ("1337\\'", True),
    ("() { :;}; /bin/sleep 15", True), ("ao khoac", False)])
def test_bo_soat_theo_chu(v, co):
    assert bool(tv.bo_soat([("x", mau(v, 0))])) == co
    assert tv.bo_soat([("x", mau(v, 0))]) == tv.bo_soat([("x", mau(v, 1))])


def test_soat_chi_thay_khi_du(tmp_path, monkeypatch, capsys):
    m = [("x", mau(v, 0, i)) for i, v in enumerate(["AND 1=1", "ao", "'OR'a='a"])]
    p = tmp_path / "tap_vang_a.csv"
    goc = {i: {"stt": i, "id": m[i - 1][1].id, "nhan": "binh_thuong", "ghi_chu": ""} for i in (1, 2, 3)}
    tv.ghi_nhan(p, goc)
    truoc = p.read_bytes()
    phim = iter("1q1")
    monkeypatch.setattr(tv, "phim", lambda: next(phim))
    tv.soat(m, p)
    assert p.read_bytes() == truoc
    assert "nhãn hiện tại: binh_thuong" not in capsys.readouterr().out
    tv.soat(m, p)
    assert [r["nhan"] for r in tv.doc_nhan(p).values()] == ["sqli", "binh_thuong", "sqli"]
    assert (tmp_path / "tap_vang_a_truoc_soat.csv").read_bytes() == truoc
    with pytest.raises(SystemExit):
        tv.soat(m, p)
