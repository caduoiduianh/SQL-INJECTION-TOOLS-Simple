import json

import pytest

from sqlidata import build
from sqlidata.loc_srbh import GIONG_SQLI, TAN_CONG_KHAC, nhom_nghi_sai_nhan
from sqlidata.rawhttp import build_raw, parse_raw
from sqlidata.schema import Sample, read_jsonl, sha256_file


def sample(body="", *, source="srbh2020", label=0, path="/", query=None, headers=None):
    raw = build_raw("POST", path, query or [], headers or [], body)
    return Sample(source=source, label=label, **parse_raw(raw))


@pytest.mark.parametrize("text", [
    "sleep(15)", "WAITFOR delay", "benchmark(", "union select", "Union ALL select",
    "' order by 3", '" group by 1', "'select", "union%2520select",
])
def test_giong_sqli(text):
    assert nhom_nghi_sai_nhan(sample(text)) == GIONG_SQLI


@pytest.mark.parametrize("text", [
    "etc/passwd", "/e$jjtc/p$jjasswd", "win.ini", "() { :", "<script", "onerror=",
    "<!--#exec cmd=...>", "%253C!--%2523EXEC",
    "jndi:", "OWASP.org", "; cat", "| sleep 3", "&ping", "`timeout 5", ";get-help", "|start-sleep",
])
def test_tan_cong_khac(text):
    assert nhom_nghi_sai_nhan(sample(text)) == TAN_CONG_KHAC


@pytest.mark.parametrize("text", [
    "sleep(now)", "union station", "select a seat", "order by 3", "O'Brien", "winXini",
    "ping", ";catalog", "a=1&cat=books", "timeout 3", "union%252520select",
    "<!-- ghi chú -->", "<!--#echo -->", "#exec",
])
def test_khong_bat(text):
    assert nhom_nghi_sai_nhan(sample(text)) is None


def test_pham_vi():
    assert nhom_nghi_sai_nhan(sample("sleep(2)", source="csic2010")) is None
    assert nhom_nghi_sai_nhan(sample("sleep(2)", label=1)) is None
    assert nhom_nghi_sai_nhan(sample("win.ini", label=-1)) is None
    headers = [("User-Agent", "sleep(2)"), ("Referer", "win.ini"), ("Cookie", "win.ini=ok")]
    query = [["action", "lostpassword"]]
    assert nhom_nghi_sai_nhan(sample(query=query, headers=headers)) is None
    assert nhom_nghi_sai_nhan(sample(query=query, path="/sleep(2)")) == GIONG_SQLI
    assert nhom_nghi_sai_nhan(sample(query=[["q", "union+select"]])) == GIONG_SQLI
    assert nhom_nghi_sai_nhan(sample(headers=[("Cookie", "k=win.ini")])) == TAN_CONG_KHAC
    assert nhom_nghi_sai_nhan(sample("sleep(2)", path="/win.ini")) == GIONG_SQLI


def test_loc_sau_chia_tap(tmp_path, monkeypatch):
    def load(*args):
        rows = [sample(text, path="/" + chr(ord("a") + i), label=int(i >= 10))
                for i, text in enumerate(["sleep(2)", "win.ini"] + ["ok"] * 18)]
        return rows, {}

    monkeypatch.setattr(build.srbh2020, "load", load)
    old, new = tmp_path / "old", tmp_path / "new"
    args = ["--srbh", "fixture", "--out"]
    build.main([*args, str(old)])
    build.main([*args, str(new), "--loc-srbh"])
    name = "srbh_nghi_sai_nhan.jsonl"
    assert not (old / name).exists()
    assert "loc_srbh" not in json.loads((old / "manifest.json").read_text())
    manifest = json.loads((new / "manifest.json").read_text())
    removed = read_jsonl(new / name)
    assert manifest["loc_srbh"]["removed_group"] == GIONG_SQLI
    assert len(removed) == manifest["loc_srbh"]["removed"] == 1
    assert manifest["files"][name] == sha256_file(new / name)
    assert removed[0].body == "sleep(2)"
    for split in ("train", "val", "test"):
        before = read_jsonl(old / f"{split}.jsonl")
        after = read_jsonl(new / f"{split}.jsonl")
        excluded = [s for s in removed if s.split == split]
        assert excluded == [s for s in before if s.body == "sleep(2)"]
        assert after == [s for s in before if s.body != "sleep(2)"]
        assert manifest["split"][split]["n"] == len(after)
        assert manifest["loc_srbh"]["by_split"][split] == {
            GIONG_SQLI: sum(s.body == "sleep(2)" for s in excluded),
            TAN_CONG_KHAC: sum(s.body == "win.ini" and s.label == 0 for s in after),
        }
