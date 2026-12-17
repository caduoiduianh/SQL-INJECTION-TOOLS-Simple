"""Kiểm thử adapter CSIC 2010 + SR-BH 2020 + scrub trên fixture (mẫu thật do nhóm dán + vài ca biên tự tạo).
Chạy: PYTHONPATH=src python tests/test_adapters.py"""
from collections import Counter
from pathlib import Path
from sqlidata.adapters import csic2010, srbh2020
from sqlidata.schema import BENIGN, OTHER_ATTACK, SQLI
from sqlidata.scrub import scrub

FX = str(Path(__file__).resolve().parent / "fixtures")


def test_csic():
    s, rep = csic2010.load(f"{FX}/csic")
    assert len(s) == 7, rep
    normal = [x for x in s if x.attack_family == "norm"]
    assert len(normal) == 3 and all(x.label == BENIGN and x.label_tier == "auto" for x in normal)
    post = [x for x in normal if x.method == "POST"][0]
    assert post.path == "/tienda1/publico/anadir.jsp" and post.content_type == "application/x-www-form-urlencoded"
    assert post.body.startswith("id=3&nombre=Vino+Rioja") and "A%F1adir" in post.body          # giữ nguyên %F1
    assert post.headers["content-length"] == str(len(post.body))                                 # CL tính lại đúng
    assert all(x.path.startswith("/") and "localhost" not in x.raw.split("\r\n")[0] for x in s)  # đã bỏ URL tuyệt đối
    anom = [x for x in s if x.attack_family != "norm"]
    c = Counter((x.label, x.label_tier) for x in anom)
    assert c[(SQLI, "heuristic")] == 2, c                      # GET + POST có DROP TABLE...
    assert c[(OTHER_ATTACK, "heuristic")] == 2, c              # id=2%2F và XSS
    print("  csic labels:", dict(c), "| other families:", sorted({x.attack_family for x in anom if x.label == OTHER_ATTACK}))


def test_srbh():
    s, rep = srbh2020.load(f"{FX}/srbh_sample.csv", caps={}, seed=1)
    print("  srbh report:", {k: v for k, v in rep.items() if not k.startswith("unique") and k != "caps"})
    assert rep["skipped_inconsistent"] == 1 and rep["skipped_unlabeled"] == 1
    assert rep["exact_dup_skipped"] == 1
    assert rep.get("skipped_malformed", 0) == 1                 # OPTIONS *
    c = Counter(x.label for x in s)
    assert c[BENIGN] == 3 and c[SQLI] == 2 and c[OTHER_ATTACK] == 1, c
    sq = [x for x in s if x.label == SQLI and x.method == "GET"][0]
    assert sq.attack_family == "capec:66|310" and sq.query[0][0] == "p4yl04d2"
    assert sq.headers["host"].startswith("249.network5")        # adapter giữ nguyên, scrub mới xử lý
    login = [x for x in s if x.method == "POST"][0]
    assert login.body == "log=admin'--&pwd=x" and login.cookies["PHPSESSID"] == "abc123"


def test_scrub_removes_fingerprints():
    s, _ = srbh2020.load(f"{FX}/srbh_sample.csv", caps={}, seed=1)
    out = [scrub(x) for x in s]
    assert {x.headers["host"] for x in out} == {"lab.local"}                                  # Host lạ biến mất
    assert not any("nmap" in x.headers["user-agent"].lower() for x in out)                    # UA Nmap biến mất
    sq = [x for x in out if x.label == SQLI and x.method == "GET"][0]
    assert sq.query == [x for x in s if x.label == SQLI and x.method == "GET"][0].query       # vùng người dùng kiểm soát giữ nguyên
    login = [x for x in out if x.method == "POST"][0]
    assert login.cookies["PHPSESSID"] == "x" and login.body == "log=admin'--&pwd=x"           # giá trị phiên bị che, body còn
    assert all(x.label_tier in ("auto", "heuristic") for x in out)


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)


def test_labeler_quote_logic_without_spaces_and_probe():
    from sqlidata.labelers import sqli_hits
    assert "quote_logic" in sqli_hits("/a", ["69469940G'OR'a='a"])
    assert "quote_logic" in sqli_hits("/a", ["x' or 1=1"])
    assert sqli_hits("/a", ["remember='INJECTED_PARAM"]) == ["probe"]
    # tên riêng có dấu nháy, chữ "or" nằm trong từ: không phải SQLi
    assert sqli_hits("/a", ["D'Orazio", "O'Brien", "gosz'czyn"]) == []
