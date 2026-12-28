"""Lưu / nạp mô hình và bọc thành một đối tượng chấm điểm dùng chung cho giao diện."""
from __future__ import annotations

import os
from pathlib import Path

import joblib
import numpy as np

from .baseline import RuleBaseline

DEFAULT_MODEL_PATH = os.environ.get("SQLI_MODEL", "models/xgb_sqli.joblib")
# Chọn trên validation sau lọc SR-BH, xem results/baseline_f09997a.csv.
BASELINE_THRESHOLD = 0.30000000000000004


class Detector:
    """Chấm điểm nghi SQLi (0..1) cho danh sách request thô."""

    def __init__(self, pipeline=None, threshold: float = 0.5, name: str = "baseline-luật", meta=None):
        self.pipeline = pipeline
        self.threshold = threshold
        self.name = name
        self.meta = meta or {}
        self._baseline = RuleBaseline(threshold)

    @property
    def is_baseline(self) -> bool:
        return self.pipeline is None

    def score(self, requests) -> np.ndarray:
        requests = list(requests)
        if self.pipeline is None:
            return self._baseline.score(requests)
        return self.pipeline.predict_proba(requests)[:, 1]


def save_model(pipeline, threshold: float, meta: dict, path: str | Path = DEFAULT_MODEL_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "threshold": threshold, "meta": meta}, path)


def load_detector(path: str | Path = DEFAULT_MODEL_PATH) -> Detector:
    """Nạp mô hình đã huấn luyện. Nếu chưa có file, trả về baseline luật."""
    path = Path(path)
    if not path.exists():
        return Detector(threshold=BASELINE_THRESHOLD)
    obj = joblib.load(path)
    meta = obj.get("meta", {})
    return Detector(obj["pipeline"], obj["threshold"], meta.get("name", "mô hình ML"), meta)
