"""Các thuật toán sẽ so sánh (mục tiêu c). XGBoost là ứng viên chính.

Danh sách đã chốt: XGBoost (chính), Logistic Regression, Linear SVM, Random Forest.
LightGBM là tùy chọn nếu còn thời gian.
"""
from __future__ import annotations

from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from xgboost import XGBClassifier

# Mô hình tuyến tính cần đưa nhóm A về cùng thang đo
NEEDS_SCALE = {"logreg": True, "linsvm": True, "rf": False, "xgb": False}
MODEL_NAMES = list(NEEDS_SCALE)


def make_model(name: str, y_train=None, seed: int = 42):
    """Tạo một mô hình theo tên. y_train dùng để bù cho lớp tấn công ít hơn."""
    if name == "logreg":
        return LogisticRegression(max_iter=3000, class_weight="balanced", solver="lbfgs", random_state=seed)
    if name == "linsvm":
        # LinearSVC không có xác suất, bọc hiệu chỉnh để có điểm 0..1
        return CalibratedClassifierCV(LinearSVC(class_weight="balanced",  max_iter=10000, random_state=seed), cv=3)
    if name == "rf":
        return RandomForestClassifier(n_estimators=300, class_weight="balanced_subsample",
                                      n_jobs=-1, random_state=seed)
    if name == "xgb":
        spw = 1.0
        if y_train is not None:
            pos = max(int((y_train == 1).sum()), 1)
            spw = max(int((y_train == 0).sum()), 1) / pos
        return XGBClassifier(n_estimators=400, max_depth=6, learning_rate=0.1,
                             subsample=0.8, colsample_bytree=0.8, scale_pos_weight=spw,
                             eval_metric="logloss", tree_method="hist", n_jobs=-1,
                             random_state=seed)
    raise ValueError(f"Không có mô hình '{name}'. Chọn trong {MODEL_NAMES}")
