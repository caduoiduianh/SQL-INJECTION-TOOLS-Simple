import csv
from collections import Counter

import pytest

from scripts import tap_vang as gold


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_blind_sample(tmp_path):
    selected, cross, strata = gold.sample()
    assert len(selected) == len(strata) == 600
    assert Counter(strata.values()) == dict.fromkeys(gold.QUOTAS, 200)
    assert len(set(r["id"] for r in cross)) == 150
    assert Counter(strata[r["id"]] for r in cross) == dict.fromkeys(gold.QUOTAS, 50)
    out = tmp_path / "blind"
    gold.prepare(out, selected, cross, strata)
    for name, key, rows in [(gold.R1, "r1_label", selected), (gold.R2, "r2_label", cross)]:
        assert read(out / name) == [{"id": r["id"], "raw": r["raw"], key: "", "ghi_chu": ""} for r in rows]
    with pytest.raises(FileExistsError):
        gold.prepare(out, selected, cross, strata)
    with pytest.raises(ValueError, match="nhãn"):
        gold.score(out, selected, cross)
    assert not (out / "gold.csv").exists()


def test_score_joins_by_id_and_exports_only_labels(tmp_path):
    rows = [{"id": str(i), "raw": f"GET /{i}"} for i in range(12)]
    gold.write_csv(tmp_path / gold.R1, ["id", "raw", "r1_label"],
                   [(i, f"GET /{i}", i % 2) for i in range(12)])
    gold.write_csv(tmp_path / gold.R2, ["id", "raw", "r2_label"],
                   [(i, f"GET /{i}", i % 2 if i else 1) for i in reversed(range(10))])
    assert gold.score(tmp_path, rows, rows[:10]) == pytest.approx(0.8)
    assert read(tmp_path / "gold.csv") == [
        {"id": i, "label": str(int(i) % 2)} for i in sorted(str(i) for i in range(12))
    ]


@pytest.mark.parametrize("ids,values", [
    ("0123", "1010"), ("0123", "0-11"), ("0122", "0101"), ("0124", "0101"), ("012", "010")
])
def test_reject_invalid_or_disagreeing_sheets(tmp_path, ids, values):
    rows = [{"id": str(i), "raw": "GET /"} for i in range(4)]
    for name, col, keys, labels in [(gold.R1, "r1_label", "0123", "0101"), (gold.R2, "r2_label", ids, values)]:
        gold.write_csv(tmp_path / name, ["id", "raw", col], [(i, "GET /", v) for i, v in zip(keys, labels)])
    with pytest.raises(ValueError):
        gold.score(tmp_path, rows, rows)
    assert not (tmp_path / "gold.csv").exists()


@pytest.mark.parametrize("bad", ["id,raw,raw,r1_label\na,x,x,1", "id,raw,r1_label\na,x,1,0",
                                "id,raw,r2_label\na,x,1", "id,raw,r1_label\na,y,1"])
def test_bad_sheet_even_when_checking_progress(tmp_path, bad):
    path = tmp_path / gold.R1
    path.write_text(bad)
    with pytest.raises(ValueError):
        gold.labels(path, "r1_label", [{"id": "a", "raw": "x"}], allow_blank=True)
