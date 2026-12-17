"""Thước đo đã chốt: Recall, F1, FPR, ROC-AUC, Recall tại FPR <= 2%.

Mục tiêu MVP: Recall >= 95%, F1 >= 0.95, FPR <= 2% trên tập test giữ riêng.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve

TARGETS = {"recall": 0.95, "f1": 0.95, "fpr": 0.02}


def metrics_at(y_true, scores, threshold: float) -> dict:
    y = np.asarray(y_true).astype(int)
    pred = (np.asarray(scores) >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"threshold": float(threshold), "precision": precision, "recall": recall,
            "f1": f1, "fpr": fpr, "tp": tp, "fp": fp, "tn": tn, "fn": fn}


def auc(y_true, scores) -> float:
    y = np.asarray(y_true)
    if len(set(y.tolist())) < 2:
        return float("nan")
    return float(roc_auc_score(y, scores))


def best_threshold_at_fpr(y_true, scores, max_fpr: float = 0.02) -> float:
    """Ngưỡng cho Recall cao nhất mà FPR vẫn <= max_fpr.

    Dùng trên tập VALIDATION để chọn ngưỡng, rồi áp ngưỡng đó lên tập test.
    """
    y = np.asarray(y_true)
    fpr, tpr, thr = roc_curve(y, scores)
    ok = np.where(fpr <= max_fpr)[0]
    i = ok[np.argmax(tpr[ok])]
    t = float(thr[i])
    return 1.0 if np.isinf(t) else t


def report(y_true, scores, threshold: float = 0.5, max_fpr: float = 0.02) -> dict:
    """Báo cáo đầy đủ tại một ngưỡng, kèm ROC-AUC và Recall tại FPR <= max_fpr."""
    r = metrics_at(y_true, scores, threshold)
    r["roc_auc"] = auc(y_true, scores)
    if len(set(np.asarray(y_true).tolist())) < 2:  # chỉ một lớp: không có đường ROC
        r["recall_at_fpr"] = float("nan")
        return r
    t = best_threshold_at_fpr(y_true, scores, max_fpr)
    r["recall_at_fpr"] = metrics_at(y_true, scores, t)["recall"]
    return r


def meets_targets(r: dict) -> dict:
    return {
        "recall>=0.95": r["recall"] >= TARGETS["recall"],
        "f1>=0.95": r["f1"] >= TARGETS["f1"],
        "fpr<=0.02": r["fpr"] <= TARGETS["fpr"],
    }
