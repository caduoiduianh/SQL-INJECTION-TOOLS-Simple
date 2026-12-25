"""Trích xuất đặc trưng (mục tiêu a).

Nhóm A: đặc trưng thủ công (đếm dấu hiệu SQLi), ra một vector số.
Nhóm B: TF-IDF trên n-gram ký tự của request đã chuẩn hóa.
Chế độ: "A", "B", "AB", hoặc thêm nhóm C (loại từ, xem tokens.py): "C", "ABC".
"""
from __future__ import annotations

import math
from collections import Counter

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler

from . import patterns as P
from .preprocess import Prepared, normalize_text, prepare
from .tokens import token_types

FEATURE_NAMES = [
    "length", "quote_count", "special_count", "strong_kw", "weak_kw",
    "tautology", "union_select", "time_based", "stacked", "info_schema",
    "quote_comment", "comment", "obf_comment", "hex", "layers", "entropy",
]


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def _either(rx, p: Prepared) -> int:
    return int(bool(rx.search(p.n1) or rx.search(p.n2)))


def handcrafted(raw: str) -> list[float]:
    """Vector đặc trưng nhóm A cho một request. Thứ tự theo FEATURE_NAMES."""
    p = prepare(raw)
    strong = max(len(P.STRONG_KW_RE.findall(p.n1)), len(P.STRONG_KW_RE.findall(p.n2)))
    weak = max(len(P.WEAK_KW_RE.findall(p.n1)), len(P.WEAK_KW_RE.findall(p.n2)))
    return [
        float(len(p.decoded)),
        float(sum(p.low.count(c) for c in "'\"")),
        float(sum(p.low.count(c) for c in ";()<>|\\")),
        float(strong),
        float(weak),
        _either(P.TAUTOLOGY_RE, p),
        _either(P.UNION_SELECT_RE, p),
        _either(P.TIME_RE, p),
        _either(P.STACKED_RE, p),
        _either(P.INFO_SCHEMA_RE, p),
        int(bool(P.QUOTE_COMMENT_RE.search(p.low) or P.QUOTE_COMMENT_RE.search(p.n1))),
        int(bool(P.COMMENT_RE.search(p.low))),
        int(bool(P.OBF_COMMENT_RE.search(p.low))),
        int(bool(P.HEX_RE.search(p.low))),
        float(p.layers),
        _entropy(p.decoded),
    ]


class HandcraftedFeatures(BaseEstimator, TransformerMixin):
    """Transformer sklearn: danh sách request thô -> ma trận đặc trưng nhóm A."""

    def fit(self, X, y=None):
        return self

    def __sklearn_is_fitted__(self):  # không có trạng thái học, luôn "đã fit"
        return True

    def transform(self, X):
        return np.array([handcrafted(r) for r in X], dtype=np.float64)

    def get_feature_names_out(self, input_features=None):
        return np.array(FEATURE_NAMES)


# Giữ cấu hình gốc để các lệnh cũ có thể tái lập kết quả.
TFIDF_CONFIGS = {
    "base": {"ngram_range": (2, 5), "max_features": 50000, "min_df": 2},
    "short": {"ngram_range": (1, 3), "max_features": 20000, "min_df": 1},
    "compact": {"ngram_range": (2, 5), "max_features": 20000, "min_df": 2},
}


def _giu_nguyen(raw: str) -> str:
    """TfidfVectorizer cần một preprocessor lưu được bằng joblib (lambda thì không)."""
    return raw


def build_features(
    mode: str = "AB", scale: bool = False, max_tfidf: int | None = None, *, tfidf: str = "base"
):
    """Tạo bộ trích xuất đặc trưng nhận vào danh sách request thô.

    tfidf: "compact" (đã chốt, quyết định #24), "base" (gốc, mặc định) hoặc
           "short" (đối chứng). Chỉ áp dụng cho B và AB.
    max_tfidf: nếu truyền, ghi đè max_features của cấu hình đã chọn.
    mode:  "A" | "B" | "AB" | "C" | "ABC". C là chuỗi loại từ nối 2-3 (tokens.py).
    scale: True nếu dùng với mô hình tuyến tính (LogReg, SVM) để đưa nhóm A
           về cùng thang đo. Mô hình dạng cây (RF, XGBoost) không cần.
    """
    if tfidf not in TFIDF_CONFIGS:
        raise ValueError(f"Cấu hình TF-IDF không hợp lệ: {tfidf}")
    mode = mode.upper()
    if mode not in {"A", "B", "AB", "C", "ABC"}:
        raise ValueError("mode phải là A, B, AB, C hoặc ABC")
    parts = []
    if "A" in mode:
        steps = [("hand", HandcraftedFeatures())]
        if scale:
            steps.append(("scale", StandardScaler()))
        parts.append(("A", Pipeline(steps)))
    if "B" in mode:
        params = TFIDF_CONFIGS[tfidf].copy()
        if max_tfidf is not None:
            params["max_features"] = max_tfidf
        parts.append((
            "B",
            TfidfVectorizer(
                preprocessor=normalize_text,
                analyzer="char",
                **params,
                sublinear_tf=True,
                lowercase=False,  # normalize_text đã chuyển chữ thường
            ),
        ))
    if "C" in mode:
        parts.append((
            "C",
            TfidfVectorizer(
                preprocessor=_giu_nguyen, tokenizer=token_types, token_pattern=None, lowercase=False,
                ngram_range=(2, 3), max_features=5000, min_df=2, sublinear_tf=True,
            ),
        ))
    return parts[0][1] if len(parts) == 1 else FeatureUnion(parts)
