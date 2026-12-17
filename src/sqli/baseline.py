"""Baseline: bộ luật cứng (không dùng học máy).

Mô hình ML phải thắng baseline này thì mới có ý nghĩa (đã chốt ở kế hoạch).
Mỗi luật có một "độ tin" w; điểm = 1 - tích(1 - w) của các luật khớp.
"""
from __future__ import annotations

import numpy as np

from . import patterns as P
from .preprocess import prepare

# (tên luật, hàm kiểm tra trên Prepared, độ tin)
RULES = [
    ("tautology", lambda p: P.TAUTOLOGY_RE.search(p.n1) or P.TAUTOLOGY_RE.search(p.n2), 0.90),
    ("union_select", lambda p: P.UNION_SELECT_RE.search(p.n1) or P.UNION_SELECT_RE.search(p.n2), 0.90),
    ("time_based", lambda p: P.TIME_RE.search(p.n1) or P.TIME_RE.search(p.n2), 0.90),
    ("stacked", lambda p: P.STACKED_RE.search(p.n1) or P.STACKED_RE.search(p.n2), 0.85),
    ("info_schema", lambda p: P.INFO_SCHEMA_RE.search(p.n1), 0.80),
    ("quote_comment", lambda p: P.QUOTE_COMMENT_RE.search(p.low), 0.85),
    ("comment", lambda p: P.COMMENT_RE.search(p.low), 0.30),
    ("obf_comment", lambda p: P.OBF_COMMENT_RE.search(p.low), 0.60),
    ("two_strong_kw", lambda p: len(P.STRONG_KW_RE.findall(p.n2)) >= 2, 0.50),
]


class RuleBaseline:
    """Có cùng giao diện score/predict với mô hình ML."""

    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold

    def hits(self, raw: str) -> list[str]:
        p = prepare(raw)
        return [name for name, fn, _ in RULES if fn(p)]

    def score_one(self, raw: str) -> float:
        p = prepare(raw)
        keep = 1.0
        for _, fn, w in RULES:
            if fn(p):
                keep *= 1.0 - w
        return 1.0 - keep

    def score(self, requests) -> np.ndarray:
        return np.array([self.score_one(r) for r in requests])

    def predict(self, requests) -> np.ndarray:
        return (self.score(requests) >= self.threshold).astype(int)
