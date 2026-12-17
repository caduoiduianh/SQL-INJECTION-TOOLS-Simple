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


def test_hardneg_new_groups_and_no_sql_questions():
    cats = {c for c, _ in hardneg.generate_values(2400)}
    assert {"ten_sach_dau_nhay", "tieng_viet_or", "ky_hieu_them", "ma_hoa_2_lop"} <= cats
    assert "cau_hoi_sql" not in cats  # code/câu hỏi SQL: giới hạn đã biết, không đưa vào dữ liệu học
    enc2 = [x for x in hardneg.load(2400) if x.attack_family == "hardneg:ma_hoa_2_lop"]
    assert enc2 and any("%25" in x.raw for x in enc2)  # thật sự mã hóa 2 lớp


def test_sqli_aug_probes():
    from sqlidata.adapters import sqli_aug
    from sqlidata.schema import SQLI
    v = sqli_aug.generate_values(500, seed=3)
    assert v == sqli_aug.generate_values(500, seed=3)
    assert {g for g, _ in v} == {"do_cot", "dau_nhay_sau_so"}
    assert all("by" in x.lower() for g, x in v if g == "do_cot")
    assert all(x[0].isdigit() or x[0] == "-" for g, x in v if g == "dau_nhay_sau_so")  # chỉ sau con số
    s = sqli_aug.load(200, seed=3)
    assert all(x.label == SQLI and x.source == "sqli_aug" for x in s)
