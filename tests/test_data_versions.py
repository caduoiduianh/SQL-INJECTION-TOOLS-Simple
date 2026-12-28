import json
import lzma

import pytest

from sqli.data import load_external, load_split
from sqlidata.rawhttp import parse_raw
from sqlidata.schema import Sample, to_jsonl_line, write_jsonl


def example(split, tier="auto"):
    return Sample(source="csic2010", label=0, split=split, group_id="group",
                  label_tier=tier, **parse_raw("GET /home HTTP/1.1\r\nHost: local\r\n\r\n"))


def test_xz_and_stale_extracted_file(tmp_path):
    files = {}
    for split in ("train", "val", "test"):
        path = tmp_path / f"{split}.jsonl"
        files[path.name] = write_jsonl([example(split)], path)
        path.with_suffix(".jsonl.xz").write_bytes(lzma.compress(path.read_bytes()))
        path.unlink()
    (tmp_path / "manifest.json").write_text(json.dumps({"files": files}))
    assert [len(frame) for frame in load_split(tmp_path)] == [1, 1, 1]
    write_jsonl([example("train"), example("train")], tmp_path / "train.jsonl")
    with pytest.raises(ValueError, match="SHA-256"):
        load_split(tmp_path)
    (tmp_path / "train.jsonl").unlink()
    (tmp_path / "train.jsonl.xz").write_bytes(lzma.compress(b""))
    with pytest.raises(ValueError, match="SHA-256"):
        load_split(tmp_path)


def test_no_csv_substitution_for_missing_split(tmp_path):
    (tmp_path / "manifest.json").write_text('{"files": {}}')
    (tmp_path / "train.csv").write_text("request,label\na,0\n")
    with pytest.raises(ValueError, match="manifest"):
        load_split(tmp_path)


def test_external_fallback_local_priority_and_gold_rejection(tmp_path):
    processed = tmp_path / "processed"
    external = tmp_path / "external"
    processed.mkdir()
    external.mkdir()
    (external / "test_external.csv").write_text("request,label,attack_family\nshared,0,\n")
    assert load_external(tmp_path / "sample") is None
    frame = load_external(processed)
    assert frame.loc[0, "request"] == "shared"
    assert frame.loc[0, "attack_family"] == ""
    (processed / "test_external.csv").write_text("request,label\nlocal,0\n")
    assert load_external(processed).loc[0, "request"] == "local"
    (processed / "test_external.csv").write_text("request,label,label_tier\nlocal,0,gold\n")
    with pytest.raises(ValueError, match="gold"):
        load_external(processed)
    (processed / "test_external.jsonl").write_text(to_jsonl_line(example(None, "gold")))
    with pytest.raises(ValueError, match="gold"):
        load_external(processed)
