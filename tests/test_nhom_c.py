import json

import joblib
import numpy as np
import pytest

from sqli.bo_sung import tao_bo_sung
from sqli.features import build_features
from sqli.model_io import load_detector
from sqli.preprocess import prepare
from sqli.tokens import token_types
from sqli.train import compare, them_bo_sung, train_xgb
from sqlidata.adapters import hardneg, httpparams, sqli_aug
from sqlidata.rawhttp import parse_raw
from sqlidata.schema import SQLI, Sample, write_jsonl


def co_cum(raw, *cum):
    t = token_types(raw)
    return any(tuple(t[i:i + len(cum)]) == cum for i in range(len(t)))


@pytest.mark.parametrize("raw", ["1 and 7=7", "BKHN01and 2996=5423", "GET /a?x=9%20AnD%201=1 HTTP/1.1"])
def test_cung_cau_truc_cho_cung_loai(raw):
    assert co_cum(raw, "N", "and", "N", "=", "N")


def test_tu_khoa_bi_che_va_nhay_cong():
    assert co_cum("un/**/ion sel/**/ect 1", "union", "select", "N")
    assert co_cum("x’ or ‘1’=’1", "'", "or", "'", "N", "'")
    assert "or" not in token_types("GET /?ten=O'Connor HTTP/1.1")


def test_ngan_cach_tung_cookie():
    assert token_types("GET /a HTTP/1.1\nCookie: a=1; b=2").count("NL") == 3


def test_mode_cu_khong_doi_va_abc_luu_duoc(tmp_path):
    rows = ["GET /?q=1' or 1=1-- HTTP/1.1", "GET /?q=ao khoac HTTP/1.1", "GET /?q=1 union select 2 HTTP/1.1"] * 3
    ab = build_features("AB", tfidf="compact").fit_transform(rows)
    f = build_features("ABC", tfidf="compact")
    abc = f.fit_transform(rows)
    assert (ab != abc[:, :ab.shape[1]]).nnz == 0 and abc.shape[1] > ab.shape[1]
    joblib.dump(f, tmp_path / "f.joblib")
    assert np.allclose(joblib.load(tmp_path / "f.joblib").transform(rows).toarray(), abc.toarray())
    with pytest.raises(ValueError):
        build_features("BC")


@pytest.fixture
def train(tmp_path):
    ds = []
    for nhan, src, gia_tri in ((0, "hardneg", [v for _, v in hardneg.generate_values(200)]),
                               (SQLI, "sqli_aug", [v for _, v in sqli_aug.generate_values(200)])):
        ds += [Sample(source=src, label=nhan, group_id=f"{src}{i}", split="train", **parse_raw(httpparams.embed(v)))
               for i, v in enumerate(gia_tri)]
    write_jsonl(ds, tmp_path / "train.jsonl")
    return tmp_path / "train.jsonl"


def test_bo_sung_can_bang_va_tat_dinh(train):
    a, b = tao_bo_sung(train, 300), tao_bo_sung(train, 300)
    assert a.equals(b)
    assert a["label"].value_counts().to_dict() == {0: 300, 1: 300}
    ti_le = a.groupby("label")["request"].apply(lambda s: s.str.contains("Cookie:").mean())
    assert abs(ti_le[0] - ti_le[1]) < 0.12
    assert a["request"].map(lambda r: prepare(r).method in {"GET", "POST"}).all()
    assert np.array_equal(a["source"].unique(), ["bo_sung"])


@pytest.fixture
def du_lieu(train):
    noi_dung = train.read_text(encoding="utf-8")
    for ten in ("val", "test"):
        (train.parent / f"{ten}.jsonl").write_text(noi_dung, encoding="utf-8")
    return train.parent


def test_train_xgb_abc_bo_sung_chi_val(du_lieu, monkeypatch):
    monkeypatch.setattr("sqli.train.tao_bo_sung", lambda p: tao_bo_sung(p, 50))
    out = du_lieu / "m.joblib"
    train_xgb(str(du_lieu), "ABC", str(out), tfidf="compact", bo_sung=True, chi_val=True)
    meta = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
    assert meta["bo_sung"] and "test" not in meta and meta["val"]["recall"] > 0.9
    assert load_detector(out).score(["GET /?q=1' or 1=1-- HTTP/1.1"]).shape == (1,)


def test_compare_chi_val_khong_doc_external(du_lieu, monkeypatch):
    monkeypatch.setattr("sqli.train.load_external", lambda _: pytest.fail("không được đọc external"))
    res = compare(str(du_lieu), ["ABC"], ["logreg"], str(du_lieu / "c.csv"), tfidf="compact", chi_val=True)
    assert set(res["split"]) == {"val"}


def test_bo_sung_can_jsonl(tmp_path):
    with pytest.raises(SystemExit):
        them_bo_sung(None, str(tmp_path))
