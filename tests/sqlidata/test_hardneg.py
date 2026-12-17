"""Kiểm thử nguồn mẫu bình thường khó (hardneg)."""
from collections import Counter

from sqlidata.adapters import hardneg
from sqlidata.schema import BENIGN


def test_hardneg_deterministic_unique_and_benign():
    a, b = hardneg.generate_values(800, seed=1), hardneg.generate_values(800, seed=1)
    assert a == b
    assert len({v for _, v in a}) == len(a)
    s = hardneg.load(400, seed=1)
    assert s and all(x.label == BENIGN and x.source == "hardneg" for x in s)
    assert all(x.attack_family.startswith("hardneg:") for x in s)


def test_hardneg_covers_all_categories():
    cats = Counter(c for c, _ in hardneg.generate_values(1600))
    assert set(cats) == set(hardneg.CATEGORIES)
    vals = [v for _, v in hardneg.generate_values(1600)]
    assert any("'" in v for v in vals) and any("ệ" in v or "ố" in v for v in vals)
