import random
import string

from sqlidata.dedup import dedup_and_cluster
from sqlidata.rawhttp import build_raw, parse_raw
from sqlidata.schema import BENIGN, SQLI, Sample


def make_sample(source, label, value):
    raw = build_raw("GET", "/search", [["q", value]], [])
    return Sample(source=source, label=label, **parse_raw(raw))


def test_conflict_removal_is_reported_by_source_and_label():
    exact = make_sample("srbh2020", BENIGN, "same-request")
    exact_conflict = make_sample("srbh2020", SQLI, "same-request")
    base = "".join(random.Random(7).choices(string.ascii_letters + string.digits, k=120))
    near_benign = make_sample("srbh2020", BENIGN, base + "a")
    near_sqli = make_sample("httpparams", SQLI, base + "b")

    kept, report = dedup_and_cluster([exact, exact_conflict, near_benign, near_sqli])

    assert kept == []
    assert report["label_conflict_removed"] == 2
    assert report["label_conflict_groups"] == 1
    assert report["label_conflict_removed_by_source_label"] == {
        "srbh2020": {"0": 1, "1": 1}
    }
    assert report["label_conflict_examples"][0]["source_label_attack_families"] == {
        "srbh2020": {"0": {"unknown": 1}, "1": {"unknown": 1}}
    }
    assert report["near_label_conflict_removed"] == 2
    assert report["near_label_conflict_groups"] == 1
    assert report["near_label_conflict_removed_by_source_label"] == {
        "httpparams": {"1": 1}, "srbh2020": {"0": 1}
    }
    assert len(report["label_conflict_examples"]) == 1
    assert len(report["near_label_conflict_examples"]) == 1
    assert "raw" not in str(report["label_conflict_examples"])
