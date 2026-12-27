"""Chỉ chấm dữ liệu giả trong thư mục tạm."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts import cham_cuoi as cc
from sqli.model_io import save_model
from sqlidata.rawhttp import build_raw, parse_raw
from sqlidata.schema import Sample, write_jsonl


class MoHinhGia:
    calls = []

    def predict_proba(self, requests):
        self.calls.append(requests)
        p = np.array([0.375 if "hit" in r else 0.1 for r in requests])
        return np.column_stack([1 - p, p])


def mau(body, label=1, source="srbh2020", path="/", headers=None):
    raw = build_raw("POST", path, [], headers or [], body)
    return Sample(source=source, label=label, group_id="g", split="test", **parse_raw(raw))


@pytest.mark.parametrize("text", ["win.ini", "/etc/passwd", "print(chr(", "%2524%257B12", "<SCRIPT"])
def test_loc_chi_srbh_nhan_mot(text):
    assert cc.tan_cong_khac(mau(text))
    assert not cc.tan_cong_khac(mau(text, label=0))
    assert not cc.tan_cong_khac(mau(text, source="csic2010"))
    assert not cc.tan_cong_khac(mau(text, headers=[("Cookie", "q=sleep(2)")]))
    assert not cc.tan_cong_khac(mau("", headers=[("User-Agent", text)]))


def test_wilson():
    assert cc.wilson(5, 10) == pytest.approx((0.236593, 0.763407), abs=1e-6)
    assert cc.wilson(0, 10)[0] == 0
    assert cc.wilson(10, 10)[1] == 1
    assert cc.wilson(0, 0) == (None, None)


MODEL = Path("gia.joblib")
ARGS = ["--model", str(MODEL)]
CHOT = [*ARGS, "--chot"]
BASE = Path("results/ket_qua_cuoi_123abcd")


@pytest.fixture
def gia(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cc.cham_stress, "git_commit_short", lambda: "123abcd")
    MoHinhGia.calls.clear()
    save_model(MoHinhGia(), 0.375, {}, MODEL)
    cc.VAL.parent.mkdir(parents=True)
    val = [mau("val hit"), mau("val miss", 0)]
    for s in val:
        s.split = "val"
    write_jsonl(val, cc.VAL)
    test = [mau("hit"), mau("win.ini"), mau("miss", 0), mau("hit 2", 0, "hardneg")]
    write_jsonl(test, cc.TEST)
    cc.EXTERNAL.parent.mkdir(parents=True)
    ext = pd.DataFrame({"request": ["ext hit", "ext miss"], "label": [1, 0]})
    ext.to_csv(cc.EXTERNAL, index=False)
    stress = Path(cc.cham_stress.DEFAULT_DATA_PATH)
    stress.parent.mkdir(parents=True)
    ext.assign(request=["stress hit", "stress miss"], source="gia", nhom=["a", "ma_sql_hop_le"],
               bien_the="vi_tri=get").to_csv(stress, index=False)
    monkeypatch.setattr(cc, "SHA", {p: cc.sha256_file(p)[:8] for p in cc.SHA})
    cc.RESULTS.mkdir()
    return test


def test_mac_dinh_chi_val(gia, capsys):
    original = MODEL.read_bytes()
    cc.main(ARGS)
    assert len(MoHinhGia.calls) == 1
    assert all("val" in r for r in MoHinhGia.calls[0])
    assert "| val |" in capsys.readouterr().out
    assert not list(cc.RESULTS.iterdir())
    assert MODEL.read_bytes() == original


@pytest.mark.parametrize("p", [cc.VAL, cc.TEST, cc.EXTERNAL])
def test_sai_bam_dung_truoc_cham(gia, p):
    p.write_bytes(b"bad")
    with pytest.raises(SystemExit):
        cc.main(CHOT)
    assert not MoHinhGia.calls


def test_thieu_model_khong_dung_baseline(gia):
    with pytest.raises(SystemExit):
        cc.main(["--model", "thieu.joblib"])


def test_chot_va_tu_choi_lan_hai(gia, capsys):
    pd.DataFrame({"id": [s.id for s in reversed(gia)],
                  "nhan": ["sqli", "khong_ro", "tan_cong_khac", "binh_thuong"]}).to_csv(cc.GOLD, index=False)
    cc.main(CHOT)
    md = BASE.with_suffix(".md").read_text(encoding="utf-8")
    assert md in capsys.readouterr().out
    assert "bỏ 1 mẫu SR-BH" in md and "Wilson 95%" in md
    assert "recall_at_fpr" not in md
    df = pd.read_csv(BASE.with_suffix(".csv")).set_index("split")
    assert list(df.index)[1:3] == ["test", "test_loc"]
    assert (df.threshold == 0.375).all()
    assert df.loc["test", ["tp", "fp", "fn", "tn"]].tolist() == [1, 1, 1, 1]
    assert df.loc["test_loc", ["n", "excluded", "fn"]].tolist() == [3, 1, 0]
    assert df.loc["test", "recall_low"] == pytest.approx(cc.wilson(1, 2)[0])
    assert pd.isna(df.loc["test:hardneg", "roc_auc"])
    assert df.loc["external", "pr_auc"] == 1
    assert df.loc["vang", ["n", "excluded", "khac_nhan"]].tolist() == [3, 1, 3]
    assert df.loc["vang:srbh2020", "khac_nhan"] == 2
    assert df.loc["vang:hardneg", "khac_nhan"] == 1
    assert df.loc["vang", "fpr_high"] == pytest.approx(cc.wilson(1, 2)[1])
    assert df.loc["stress", "n"] == 2
    assert df.loc["stress_khong_ma_sql_hop_le", "n"] == 1
    assert len(MoHinhGia.calls) == 4
    with pytest.raises(SystemExit):
        cc.main(CHOT)
    assert len(MoHinhGia.calls) == 4


@pytest.mark.parametrize("suffix", [".csv", ".md"])
def test_mot_file_da_du_de_chan(gia, suffix):
    path = BASE.with_suffix(suffix)
    path.write_bytes(b"old")
    with pytest.raises(SystemExit):
        cc.main(CHOT)
    assert path.read_bytes() == b"old"
    assert not MoHinhGia.calls


def test_ket_qua_cua_commit_khac_van_chan(gia):
    (cc.RESULTS / "ket_qua_cuoi_7654321.md").write_text("cu", encoding="utf-8")
    with pytest.raises(SystemExit):
        cc.main([*CHOT, "--khong-vang"])
    assert not MoHinhGia.calls


def test_thieu_vang_thi_dung(gia):
    with pytest.raises(SystemExit):
        cc.main(CHOT)
    assert not MoHinhGia.calls
    assert not list(cc.RESULTS.iterdir())


def test_khong_vang_phai_chon_ro(gia):
    cc.main([*CHOT, "--khong-vang"])
    assert "Chưa có tập vàng" in BASE.with_suffix(".md").read_text(encoding="utf-8")


def test_id_vang_sai_khong_cham_test(gia):
    cc.GOLD.write_text("id,nhan\nsai,sqli\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        cc.main(CHOT)
    assert len(MoHinhGia.calls) == 1
    assert not BASE.with_suffix(".csv").exists()


def test_huong_dan_co_cac_ca_de_nham():
    doc = Path(__file__).resolve().parents[1] / "docs/du-lieu/gold_set_workflow.md"
    section = doc.read_text(encoding="utf-8").split("## Dễ gán nhầm")[1]
    for marker, label in [("regexp_substring", "sqli"), ("<!--#exec", "tan_cong_khac"),
                          ("{{ ... }}", "binh_thuong")]:
        assert any(marker in line and label in line for line in section.splitlines())
