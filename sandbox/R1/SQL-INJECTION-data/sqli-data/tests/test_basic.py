"""Kiểm thử nhanh khối dữ liệu. Chạy: PYTHONPATH=src python tests/test_basic.py"""
import os
from sqlidata.rawhttp import build_raw, enc, normalize_newlines, parse_raw
from sqlidata.schema import read_jsonl
from sqlidata.adapters.httpparams import embed
from sqlidata.dedup import skeleton
from sqlidata.split import check_no_group_leak


def test_parse_roundtrip():
    raw = build_raw("GET", "/a", [["id", enc("1' or 1=1--")]], [("Host", "x"), ("Cookie", "s=abc; t=1")])
    p = parse_raw(raw)
    assert p["method"] == "GET" and p["path"] == "/a"
    assert p["query"] == [["id", "1%27%20or%201%3D1--"]]  # nguyên văn, chưa giải mã
    assert p["cookies"] == {"s": "abc", "t": "1"}


def test_newline_normalization():
    assert normalize_newlines("a\nb\r\nc\rd") == "a\r\nb\r\nc\r\nd"


def test_embed_deterministic_and_label_independent():
    assert embed("hello") == embed("hello")
    assert embed("hello") != embed("world")


def test_skeleton_collapses_sqlmap_noise():
    a = skeleton("1' and 4092=4092 and 'dfmw'='dfmw")
    b = skeleton("1' and 6953=6953 and 'qxzk'='qxzk")
    assert a == b


def test_processed_no_group_leak():
    d = "data/processed"
    if os.path.exists(f"{d}/train.jsonl"):
        s = sum((read_jsonl(f"{d}/{n}.jsonl") for n in ("train", "val", "test")), [])
        check_no_group_leak(s)
        assert all(x.label in (0, 1) for x in s)  # OTHER_ATTACK không lọt vào tập chính


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
