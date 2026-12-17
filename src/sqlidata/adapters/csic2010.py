"""CSIC 2010 -> Sample.

Đầu vào: thư mục chứa normalTrafficTraining.txt, normalTrafficTest.txt, anomalousTrafficTest.txt
(request thô, URL tuyệt đối ở dòng đầu, các request cách nhau bằng dòng trống).

Nhãn:
  - file normal*     -> BENIGN (label_tier=auto)
  - file anomalous*  -> KHÔNG có nhãn loại trong file. Dùng labelers.sqli_hits:
        có dấu hiệu SQLi -> SQLI (label_tier=heuristic), còn lại -> OTHER_ATTACK (label_tier=heuristic).
    Nhãn này có nhiễu và có vòng tròn với đối chứng luật; xem labelers.py và data card.
Mã hóa: đọc latin-1 (1 byte = 1 ký tự, không bao giờ lỗi). Giá trị trong query/body gần như đã %-mã hóa.
"""
from __future__ import annotations

import os
import re
from collections import Counter

from ..labelers import sqli_hits
from ..rawhttp import clean_target, compose_raw, parse_raw
from ..schema import BENIGN, OTHER_ATTACK, SQLI, Sample

REQ_RE = re.compile(r"^(GET|POST|PUT|HEAD|DELETE|OPTIONS|TRACE|CONNECT|PATCH) (\S+) HTTP/1\.[01]\s*$")
BODY_METHODS = {"POST", "PUT", "PATCH"}


def iter_requests(text: str):
    """Sinh (method, target, headers[list], body) từ nội dung file."""
    lines = re.split(r"\r?\n", text)
    i, n = 0, len(lines)
    while i < n:
        m = REQ_RE.match(lines[i])
        if not m:
            i += 1
            continue
        method, target = m.groups()
        i += 1
        headers = []
        while i < n and lines[i].strip() != "" and not REQ_RE.match(lines[i]):
            k, _, v = lines[i].partition(":")
            headers.append((k.strip(), v.strip()))
            i += 1
        if i < n and lines[i].strip() == "":
            i += 1
        body = ""
        if method in BODY_METHODS:
            chunk = []
            while i < n and not REQ_RE.match(lines[i]):
                chunk.append(lines[i])
                i += 1
            body = "\n".join(chunk).rstrip("\r\n ")
        yield method, target, headers, body


def load_file(path: str, anomalous: bool, report: Counter) -> list[Sample]:
    with open(path, encoding="latin-1", newline="") as f:
        text = f.read()
    out = []
    for method, target, headers, body in iter_requests(text):
        t = clean_target(target)
        if t is None:
            report["skipped_bad_target"] += 1
            continue
        try:
            fields = parse_raw(compose_raw(method, t, headers, body))
            if not anomalous:
                label, tier, fam = BENIGN, "auto", "norm"
            else:
                hits = sqli_hits(fields["path"], [v for _, v in fields["query"]] + [fields["body"]] + list(fields["cookies"].values()))
                if hits:
                    label, tier, fam = SQLI, "heuristic", "csic_anom:sqli:" + "|".join(hits)
                else:
                    label, tier, fam = OTHER_ATTACK, "heuristic", "csic_anom:other"
            s = Sample(source="csic2010", label=label, label_tier=tier, attack_family=fam, **fields)
            s.validate()
            out.append(s)
            report[f"{os.path.basename(path)}:label={label}"] += 1
        except (AssertionError, ValueError):
            report["skipped_invalid"] += 1
    return out


def load(directory: str):
    report, samples = Counter(), []
    files = sorted(f for f in os.listdir(directory) if f.lower().endswith(".txt"))
    assert files, f"không thấy file .txt trong {directory}"
    for fn in files:
        samples += load_file(os.path.join(directory, fn), "anomalous" in fn.lower(), report)
    return samples, dict(report)
