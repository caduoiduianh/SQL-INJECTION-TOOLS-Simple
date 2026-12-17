"""Kiểm thử cơ bản cho tiền xử lý, đặc trưng, baseline, đánh giá và chia dữ liệu."""
import numpy as np
import pandas as pd

from sqli.baseline import RuleBaseline
from sqli.data import dedupe, looks_like_sqli, payload_to_request, split
from sqli.evaluate import best_threshold_at_fpr, metrics_at
from sqli.explain import highlight_html, signals
from sqli.features import FEATURE_NAMES, build_features, handcrafted
from sqli.preprocess import decode_layers, extract_target, normalize_text, prepare, split_requests

NORMAL = "GET /search?q=laptop+gia+re&page=2 HTTP/1.1\nHost: shop.example.com"
ATTACK = "GET /login?user=admin%27%20OR%20%271%27%3D%271%27%20--%20&pass=x HTTP/1.1\nHost: a"
OBF = "GET /search?q=1%2527%2520UN/**/ION%2520SEL/**/ECT%2520NULL-- HTTP/1.1"
OBRIEN = "POST /login HTTP/1.1\nHost: a\n\nusername=O%27Brien&password=abc123"


def test_extract_target_get_and_post():
    assert extract_target(NORMAL) == ("GET", "/search?q=laptop+gia+re&page=2")
    m, t = extract_target(OBRIEN)
    assert m == "POST" and t.endswith("username=O%27Brien&password=abc123")


def test_extract_target_strips_host():
    _, t = extract_target("GET http://localhost:8080/tienda1/a.jsp?id=3 HTTP/1.1")
    assert t == "/tienda1/a.jsp?id=3"


def test_extract_target_plain_payload():
    assert extract_target("1' OR 1=1 --") == ("", "1' OR 1=1 --")


def test_decode_layers():
    assert decode_layers("%2527") == ("'", 2)
    assert decode_layers("a+b") == ("a b", 0)


def test_obfuscation_is_normalized():
    p = prepare(OBF)
    assert p.layers == 2
    assert "union select" in p.n2


def test_baseline_separates():
    b = RuleBaseline()
    assert b.score_one(ATTACK) >= 0.5
    assert b.score_one(OBF) >= 0.5
    assert b.score_one(NORMAL) < 0.5
    assert b.score_one(OBRIEN) < 0.5  # dấu nháy trong tên không phải tấn công


def test_handcrafted_shape_and_signal():
    v = handcrafted(ATTACK)
    assert len(v) == len(FEATURE_NAMES)
    d = dict(zip(FEATURE_NAMES, v))
    assert d["tautology"] == 1 and d["quote_comment"] == 1 and d["union_select"] == 0
    assert handcrafted(NORMAL)[FEATURE_NAMES.index("tautology")] == 0


def test_build_features_modes():
    X = [NORMAL, ATTACK, OBF, OBRIEN] * 3
    for mode in ("A", "B", "AB"):
        f = build_features(mode)
        out = f.fit_transform(X)
        assert out.shape[0] == len(X)


def test_metrics_and_threshold():
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    s = np.array([0.1, 0.2, 0.3, 0.6, 0.4, 0.7, 0.8, 0.9])
    m = metrics_at(y, s, 0.5)
    assert m["tp"] == 3 and m["fp"] == 1 and m["fn"] == 1 and m["tn"] == 3
    t = best_threshold_at_fpr(y, s, max_fpr=0.0)
    assert metrics_at(y, s, t)["fpr"] == 0.0


def test_looks_like_sqli_filter():
    assert looks_like_sqli(ATTACK)
    assert not looks_like_sqli("GET /a?x=<script>alert(1)</script> HTTP/1.1")  # XSS bị loại
    assert not looks_like_sqli(NORMAL)


def test_split_stratified_and_dedupe():
    rows = [(f"GET /p?id={i} HTTP/1.1", 0, "n") for i in range(200)]
    rows += [(payload_to_request(f"1' OR {i}={i} --"), 1, "p") for i in range(100)]
    rows += [rows[0], rows[0]]  # trùng
    df = dedupe(pd.DataFrame(rows, columns=["request", "label", "source"]))
    assert len(df) == 300
    tr, va, te = split(df)
    assert len(tr) + len(va) + len(te) == 300
    assert not set(tr["request"]) & set(te["request"])
    assert abs(tr["label"].mean() - te["label"].mean()) < 0.05


def test_split_requests():
    log = NORMAL + "\n\n" + OBRIEN + "\n\n" + ATTACK
    assert len(split_requests(log)) == 3
    assert split_requests("a=1\nb=2\n\nc=3") == ["a=1", "b=2", "c=3"]


def test_highlight_escapes_html():
    html, _ = highlight_html("GET /a?x=<script>alert(1)</script> HTTP/1.1")
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert any(s["signal"].startswith("Mẫu điều kiện") for s in signals(ATTACK))
    assert normalize_text(OBF)


def test_extract_target_includes_cookie_values_only():
    raw = ("GET /a?x=1 HTTP/1.1\nHost: lab.local\nUser-Agent: sqlmap/1.7\n"
           "Cookie: sid=x; search=1%27%20or%201%3D1--\n\n")
    m, t = extract_target(raw)
    assert m == "GET" and t.split("\n") == ["/a?x=1", "sid=x", "search=1%27%20or%201%3D1--"]
    assert "sqlmap" not in t and "lab.local" not in t


def test_load_split_reads_sqlidata_jsonl(tmp_path):
    from sqli.data import load_split
    from sqlidata.rawhttp import build_raw, enc, parse_raw
    from sqlidata.schema import Sample, write_jsonl
    for i, name in enumerate(("train", "val", "test")):
        rows = []
        for j, (v, y) in enumerate([("laptop", 0), ("1' or 1=1--", 1)]):
            f = parse_raw(build_raw("GET", "/s", [["q", enc(f"{v}{i}{j}")]], [("Host", "lab.local")]))
            rows.append(Sample(source="csic2010", label=y, split=name, group_id=f"g{i}{j}", **f))
        write_jsonl(rows, str(tmp_path / f"{name}.jsonl"))
    tr, va, te = load_split(tmp_path)
    assert list(tr.columns) == ["request", "label", "source", "attack_family"]
    assert tr["label"].tolist() == [0, 1] and tr["request"][1].startswith("GET /s?q=")


def test_eval_parts_by_source_and_single_class_report():
    import pandas as pd
    from sqli.evaluate import report
    from sqli.train import eval_parts
    te = pd.DataFrame({"request": ["a", "b", "c"], "label": [0, 1, 0], "source": ["csic2010", "csic2010", "hardneg"]})
    assert [n for n, _ in eval_parts(te, None)] == ["test", "test:csic2010", "test:hardneg"]
    r = report([0, 0, 0], [0.1, 0.9, 0.2], 0.5)
    assert abs(r["fpr"] - 1 / 3) < 1e-9 and r["recall_at_fpr"] != r["recall_at_fpr"]  # NaN
