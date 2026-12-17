"""SR-BH 2020 (data_capec_multilabel.csv) -> Sample.

CSV ~907K dòng, đọc theo chunk, KHÔNG nạp hết vào bộ nhớ:
  - hai lượt đọc, phát hiện xung đột trước khi lấy mẫu,
  - chỉ gộp bản sao cùng nội dung VÀ cùng nhãn; giữ mọi đại diện khác nhãn,
  - reservoir sampling theo nhãn với trần `caps` để khống chế kích thước (tất định theo seed).

Nhãn từ các cột CAPEC:
  "000 - Normal" == 1                      -> BENIGN
  "66 - SQL Injection" == 1                -> SQLI (kể cả khi đồng thời mang nhãn CAPEC khác)
  chỉ mang nhãn CAPEC khác                 -> OTHER_ATTACK
  không nhãn nào / vừa Normal vừa tấn công -> bỏ, ghi vào báo cáo
Nhãn gốc do ModSecurity gán rồi rà tay/bán tự động: vẫn có thể sai (xem data card).
"""
from __future__ import annotations

import random
import re
from collections import Counter

import pandas as pd

from ..rawhttp import clean_target, compose_raw, parse_raw
from ..schema import BENIGN, OTHER_ATTACK, SQLI, Sample
from ..dedup import content_key

NORMAL_COL = "000 - Normal"
SQLI_COL = "66 - SQL Injection"
CAPEC_RE = re.compile(r"^\d{2,3} - ")

HEADER_COLS = [("Host", "request_host"), ("User-Agent", "request_user_agent"), ("Referer", "request_referer"),
               ("Origin", "request_origin"), ("Cookie", "request_cookie"), ("Content-Type", "request_content_type"),
               ("Accept", "request_accept"), ("Accept-Language", "request_accept_language"),
               ("Accept-Encoding", "request_accept_encoding")]


def _label(rec: dict, capec_cols: list[str]):
    active = [c for c in capec_cols if rec.get(c) == "1"]
    if not active:
        return None, "unlabeled"
    if NORMAL_COL in active:
        return (BENIGN, "capec:000") if len(active) == 1 else (None, "inconsistent")
    fam = "capec:" + "|".join(c.split(" - ")[0] for c in active)
    return (SQLI if SQLI_COL in active else OTHER_ATTACK), fam


def _to_sample(rec: dict, label: int, fam: str) -> Sample | None:
    method = rec["request_http_method"].strip().upper()
    target = clean_target(rec["request_http_request"])
    if target is None or not method.isalpha():
        return None
    clean = lambda v: re.sub(r"[\r\n]+", " ", v)
    headers = [(k, clean(rec[c])) for k, c in HEADER_COLS if rec.get(c, "") != ""]
    body = rec.get("request_body", "")
    fields = parse_raw(compose_raw(method, target, headers, body))
    s = Sample(source="srbh2020", label=label, attack_family=fam, timestamp=rec.get("timestamp") or None, **fields)
    s.validate()
    return s


def load(path: str, caps: dict | None = None, seed: int = 42, chunksize: int = 100_000):
    """Caps apply to non-conflicting unique content (0/None = unlimited).

    Conflict representatives bypass caps and reach common dedup for removal.
    Input must be a stable local CSV across both passes.
    """
    caps = caps or {}
    if any(type(v) is not int or v < 0 for v in caps.values() if v is not None):
        raise ValueError("caps must be nonnegative integers or None")
    caps = {k: (v or None) for k, v in caps.items()}
    rng = random.Random(seed)
    rep = Counter()

    def records(count=False):
        for chunk in pd.read_csv(path, dtype=str, keep_default_na=False, chunksize=chunksize,
                                 encoding="utf-8", encoding_errors="replace"):
            cols = [c for c in chunk.columns if CAPEC_RE.match(c)]
            if NORMAL_COL not in cols or SQLI_COL not in cols:
                raise ValueError("missing required CAPEC columns")
            for rec in chunk.to_dict("records"):
                if count:
                    rep["rows"] += 1
                label, fam = _label(rec, cols)
                if label is None:
                    if count:
                        rep[f"skipped_{fam}"] += 1
                    continue
                try:
                    sample = _to_sample(rec, label, fam)
                except (AssertionError, ValueError):
                    sample = None
                if sample is None:
                    if count:
                        rep["skipped_malformed"] += 1
                    continue
                yield sample

    # Two passes: discover ALL conflicting labels before reservoir sampling.
    # Signatures match common exact dedup (including session-cookie exclusion).
    # Keep one representative PER LABEL, never first-label-wins.
    labels_by_key = {}
    for sample in records(count=True):
        labels_by_key.setdefault(content_key(sample), set()).add(sample.label)
    conflicts = {key for key, labels in labels_by_key.items() if len(labels) > 1}
    rep["conflicting_keys"] = len(conflicts)
    res = {BENIGN: [], SQLI: [], OTHER_ATTACK: []}
    n_unique, regular_counts, seen, conflict_samples = Counter(), Counter(), set(), []
    for sample in records():
        key = content_key(sample)
        variant = (key, sample.label)
        if variant in seen:
            rep["exact_dup_skipped"] += 1  # same content AND same label only
            continue
        seen.add(variant)
        n_unique[sample.label] += 1
        if key in conflicts:
            # Bypass caps: otherwise one side might disappear and evade common
            # conflict removal. These representatives are removed downstream.
            conflict_samples.append(sample)
            continue
        regular_counts[sample.label] += 1
        items, cap = res[sample.label], caps.get(sample.label)
        if cap is None or len(items) < cap:
            items.append(sample)
        else:
            # Count only non-conflicting unique rows for reservoir Algorithm R.
            j = rng.randrange(regular_counts[sample.label])
            if j < cap:
                items[j] = sample
    samples = [s for items in res.values() for s in items] + conflict_samples
    rep["conflict_representatives_preserved"] = len(conflict_samples)
    rep.update({f"unique_label={k}": v for k, v in n_unique.items()})
    rep.update({f"kept_label={k}": sum(s.label == k for s in samples) for k in res})
    rep["caps"] = {str(k): v for k, v in caps.items()}
    return samples, dict(rep)
