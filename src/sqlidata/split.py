"""Chia tập 60/20/20 theo CỤM (group_id), phân tầng theo nhãn.

- Không cụm nào nằm ở hai tập khác nhau.
- Tập test giữ nguyên phân phối tự nhiên, KHÔNG cân bằng nhân tạo.
- Tất định: cùng đầu vào + cùng seed -> cùng kết quả, cùng SHA-256.
"""
from __future__ import annotations

from collections import Counter

from .schema import BENIGN, SQLI, Sample

# 5 fold: 0,1,2 -> train (60%), 3 -> val (20%), 4 -> test (20%)
FOLD_TO_SPLIT = {0: "train", 1: "train", 2: "train", 3: "val", 4: "test"}


def split_samples(samples: list[Sample], seed: int = 42):
    for s in samples:
        s.validate()
        if s.label_tier == "gold":
            raise ValueError("gold requires a separate evaluation workflow; automatic split refused")
        if not s.group_id:
            raise ValueError("group_id required before split")
    main = sorted((s for s in samples if s.label in (BENIGN, SQLI)), key=lambda s: s.id)
    other = [s for s in samples if s.label not in (BENIGN, SQLI)]
    if not main:
        for s in other:
            s.split = "other_attack"
        return [], other
    y = [s.label for s in main]
    g = [s.group_id for s in main]
    from sklearn.model_selection import StratifiedGroupKFold
    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    for fold, (_, idx) in enumerate(skf.split(main, y, g)):
        for i in idx:
            main[i].split = FOLD_TO_SPLIT[fold]
    for s in other:
        s.split = "other_attack"  # không vào train/val/test chính
    return main, other


def check_no_group_leak(samples: list[Sample]) -> None:
    seen = {}
    for s in samples:
        if s.split in ("train", "val", "test"):
            s.validate(processed=True)
            prev = seen.setdefault(s.group_id, s.split)
            if prev != s.split:
                raise ValueError(f"group {s.group_id} occurs in {prev} and {s.split}")


def summarize(samples: list[Sample]) -> dict:
    out = {}
    for sp in ("train", "val", "test"):
        part = [s for s in samples if s.split == sp]
        c = Counter(s.label for s in part)
        out[sp] = {"n": len(part), "benign": c.get(BENIGN, 0), "sqli": c.get(SQLI, 0),
                   "sqli_rate": round(c.get(SQLI, 0) / max(len(part), 1), 4)}
    return out
