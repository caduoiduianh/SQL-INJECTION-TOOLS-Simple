"""Thước đo đã chốt: Recall, F1, FPR, ROC-AUC, PR-AUC, Recall tại FPR <= 2%.

Mục tiêu MVP: Recall >= 95%, F1 >= 0.95, FPR <= 2% trên tập test giữ riêng,
tại ngưỡng chọn trên VALIDATION rồi giữ cố định.

``recall_at_fpr`` là chỉ số tham khảo (oracle): ngưỡng được chọn lại trên chính
tập đang chấm, nên KHÔNG phải recall đạt được khi triển khai. So sánh mô hình
dùng ``recall`` và ``fpr`` tại ``threshold``.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

TARGETS = {"recall": 0.95, "f1": 0.95, "fpr": 0.02}


def _arrays(y_true, scores):
    y = np.asarray(y_true)
    s = np.asarray(scores, dtype=float)
    if y.ndim != 1 or s.ndim != 1 or len(y) != len(s) or not len(y):
        raise ValueError("Nhãn và điểm phải là mảng 1 chiều, cùng độ dài, không rỗng")
    if not np.all(np.isin(y, [0, 1])):
        raise ValueError("Nhãn chỉ được là 0 hoặc 1")
    if not np.all(np.isfinite(s)):
        raise ValueError("Điểm phải là số hữu hạn (không NaN/Inf)")
    return y.astype(int), s


def metrics_at(y_true, scores, threshold: float) -> dict:
    y, s = _arrays(y_true, scores)
    if np.isnan(threshold):
        raise ValueError("Ngưỡng không được là NaN")
    pred = (s >= threshold).astype(int)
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
    y, s = _arrays(y_true, scores)
    return float(roc_auc_score(y, s)) if len(np.unique(y)) == 2 else float("nan")


def best_threshold_at_fpr(y_true, scores, max_fpr: float = 0.02) -> float:
    """Ngưỡng cho Recall cao nhất mà FPR vẫn <= max_fpr. Chỉ dùng trên VALIDATION.

    Hòa thì ưu tiên FPR thấp hơn, rồi ngưỡng cao hơn. Nếu không có ngưỡng nào
    cảnh báo được mà vẫn giữ FPR, trả về số ngay trên max(score), để cả điểm
    đúng bằng 1.0 cũng không bị cảnh báo.
    """
    y, s = _arrays(y_true, scores)
    if len(np.unique(y)) != 2:
        raise ValueError("Chọn ngưỡng cần validation có đủ cả hai lớp (both classes)")
    if not 0 <= max_fpr <= 1:
        raise ValueError("max_fpr phải nằm trong [0, 1]")
    fpr, tpr, thr = roc_curve(y, s, drop_intermediate=False)
    possible = np.flatnonzero(fpr <= max_fpr + 1e-12)
    # Ưu tiên TPR cao nhất, rồi FPR thấp nhất, rồi ngưỡng cao nhất.
    idx = min(possible, key=lambda i: (-tpr[i], fpr[i], -thr[i]))
    chosen = float(thr[idx])
    if np.isinf(chosen):
        return float(np.nextafter(s.max(), np.inf))
    return chosen


def report(y_true, scores, threshold: float = 0.5, max_fpr: float = 0.02) -> dict:
    """Báo cáo tại một ngưỡng cố định, kèm ROC-AUC, PR-AUC và recall_at_fpr.

    ``recall_at_fpr`` chọn lại ngưỡng trên chính tập này (oracle), giữ lại để
    so với kết quả cũ. Không dùng nó để chọn ngưỡng hay chọn mô hình.
    """
    y, s = _arrays(y_true, scores)
    r = metrics_at(y, s, threshold)
    r["roc_auc"] = auc(y, s)
    r["pr_auc"] = float(average_precision_score(y, s)) if len(np.unique(y)) == 2 else float("nan")
    r["recall_at_fpr"] = (metrics_at(y, s, best_threshold_at_fpr(y, s, max_fpr))["recall"]
                          if len(np.unique(y)) == 2 else float("nan"))
    return r


def meets_targets(r: dict) -> dict:
    return {
        "recall>=0.95": r["recall"] >= TARGETS["recall"],
        "f1>=0.95": r["f1"] >= TARGETS["f1"],
        "fpr<=0.02": r["fpr"] <= TARGETS["fpr"],
    }


def threshold_by_source(y_true, scores, sources, max_fpr: float = 0.02) -> float:
    """Ngưỡng giữ FPR <= max_fpr ở từng nguồn, lấy ngưỡng cao nhất. Chỉ dùng trên VALIDATION.

    Nguồn không có mẫu nhãn 0 (ví dụ sqli_aug) được bỏ qua. Nguồn ít mẫu nhãn 0
    cho ngưỡng chặt: dưới 1/max_fpr mẫu thì không mẫu nào được phép báo nhầm.
    Ngưỡng nhích lên theo bước của float32, vì XGBoost trả điểm float32: bước
    float64 sẽ bị làm tròn mất khi app so sánh trực tiếp ``score >= threshold``.
    """
    y, s = _arrays(y_true, scores)
    src = np.asarray(sources).astype(str)
    if len(src) != len(y):
        raise ValueError("Nguồn phải cùng độ dài với nhãn")
    if not 0 <= max_fpr <= 1:
        raise ValueError("max_fpr phải nằm trong [0, 1]")
    thresholds = []
    for name in np.unique(src):
        neg = s[(src == name) & (y == 0)]
        if len(neg):
            q = np.quantile(neg, 1 - max_fpr, method="higher")
            thresholds.append(float(np.nextafter(np.float32(q), np.float32(np.inf))))
    if not thresholds:
        raise ValueError("Cần ít nhất một mẫu nhãn 0 để chọn ngưỡng")
    return max(thresholds)
