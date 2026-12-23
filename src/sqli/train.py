"""Huấn luyện và so sánh thuật toán.

Hai lệnh:
  python -m sqli.train compare   --data data/processed --modes A B AB
      -> thi các thuật toán + baseline trên cùng tập test, ghi results/compare.csv
  python -m sqli.train train-xgb --data data/processed --mode AB --tfidf compact
      -> huấn luyện XGBoost, chọn ngưỡng trên validation (FPR <= 2%),
         lưu models/xgb_sqli.joblib cho giao diện dùng

Quy tắc thi công bằng: cùng dữ liệu, cùng đặc trưng, cùng tập test. Ngưỡng được chọn
trên VALIDATION rồi áp lên TEST; không bao giờ chỉnh bằng tập test.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd
from sklearn.pipeline import Pipeline

from .baseline import RuleBaseline
from .data import load_external, load_split
from .evaluate import meets_targets, report, threshold_by_source
from .features import TFIDF_CONFIGS, build_features
from .model_io import save_model
from .models import MODEL_NAMES, NEEDS_SCALE, make_model

MAX_FPR = 0.02


def build_pipeline(model: str, mode: str, y_train, *, tfidf: str = "base") -> Pipeline:
    feats = build_features(mode, scale=NEEDS_SCALE[model], tfidf=tfidf)
    return Pipeline([("features", feats), ("clf", make_model(model, y_train))])


def _row(name, mode, split, rep, fit_s=None):
    return {"model": name, "features": mode, "split": split, **{
        k: rep[k] for k in ("threshold", "precision", "recall", "f1", "fpr", "roc_auc", "pr_auc", "recall_at_fpr")},
        "fit_seconds": fit_s}


def eval_parts(te: pd.DataFrame, ext: pd.DataFrame | None):
    """Các phần dùng để chấm: test chung, test tách theo từng nguồn, tập test ngoài (nếu có).

    Báo cáo theo nguồn vì độ khó rất khác nhau (HttpParams quá dễ, SR-BH khó nhất).
    Nguồn chỉ có một nhãn (ví dụ hardneg toàn bình thường) thì chỉ FPR có nghĩa.
    """
    parts = [("test", te)]
    if "source" in te and te["source"].nunique() > 1:
        parts += [(f"test:{src}", d) for src, d in te.groupby("source")]
    if ext is not None:
        parts.append(("external", ext))
    return parts


def compare(data_dir: str, modes, models, out: str, only_baseline: bool = False, *, tfidf: str = "base"):
    tr, va, te = load_split(data_dir)
    ext = load_external(data_dir)
    parts = [("val", va)] + eval_parts(te, ext)  # hàng val dùng để chọn mô hình, không chọn trên test
    rows = []

    base = RuleBaseline()
    # Baseline chọn ngưỡng trên cùng tập validation như mô hình ML (trước đây cố định 0.5).
    base_thr = threshold_by_source(va["label"], base.score(va["request"]),
                                   va["source"], MAX_FPR)
    for split_name, d in parts:
        s = base.score(d["request"])
        rows.append(_row("baseline-luật", "-", split_name, report(d["label"], s, base_thr, MAX_FPR)))

    if not only_baseline:
        for mode in modes:
            for m in models:
                t0 = time.time()
                pipe = build_pipeline(m, mode, tr["label"].values, tfidf=tfidf)
                pipe.fit(tr["request"], tr["label"])
                fit_s = round(time.time() - t0, 1)
                sv = pipe.predict_proba(va["request"])[:, 1]
                thr = threshold_by_source(va["label"], sv, va["source"], MAX_FPR)  # chọn trên VAL
                for split_name, d in parts:
                    s = pipe.predict_proba(d["request"])[:, 1]
                    rows.append(_row(m, mode, split_name, report(d["label"], s, thr, MAX_FPR), fit_s))
                print(f"[compare] xong {m} / {mode} ({fit_s}s)")

    res = pd.DataFrame(rows)
    res["tfidf"] = res["features"].map({"B": tfidf, "AB": tfidf}).fillna("-")
    # recall_at_fpr là chỉ số oracle; không chọn mô hình dựa trên các hàng test.
    print("[compare] Lưu ý: recall_at_fpr là chỉ số oracle theo từng split; "
          "recall/fpr dùng threshold cố định từ validation.")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(out, index=False)
    show = res.copy()
    for c in ("precision", "recall", "f1", "fpr", "roc_auc", "pr_auc", "recall_at_fpr"):
        show[c] = show[c].round(4)
    print(show.drop(columns=["threshold"]).to_string(index=False))
    print(f"\nĐã ghi {out}")
    return res


def train_xgb(data_dir: str, mode: str, out: str, *, tfidf: str = "base"):
    tr, va, te = load_split(data_dir)
    pipe = build_pipeline("xgb", mode, tr["label"].values, tfidf=tfidf)
    pipe.fit(tr["request"], tr["label"])
    thr = threshold_by_source(va["label"], pipe.predict_proba(va["request"])[:, 1],
                              va["source"], MAX_FPR)
    rep = report(te["label"], pipe.predict_proba(te["request"])[:, 1], thr, MAX_FPR)
    meta = {"name": f"XGBoost ({mode})", "features": mode, "threshold_chosen_on": "val",
            "threshold_method": "theo_nguon",
            "max_fpr": MAX_FPR, "test": rep, "targets_met": meets_targets(rep)}
    if "B" in mode.upper():
        meta["tfidf"] = tfidf
        meta["tfidf_params"] = TFIDF_CONFIGS[tfidf].copy()
        if tfidf != "base":
            meta["name"] = f"XGBoost ({mode} {tfidf})"
    save_model(pipe, thr, meta, out)
    Path(out).with_suffix(".json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    print(f"\nĐã lưu mô hình: {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compare")
    c.add_argument("--data", default="data/processed")
    c.add_argument("--modes", nargs="+", default=["A", "B", "AB"])
    c.add_argument("--models", nargs="+", default=MODEL_NAMES, choices=MODEL_NAMES)
    c.add_argument("--out", default="results/compare.csv")
    c.add_argument("--only-baseline", action="store_true")
    t = sub.add_parser("train-xgb")
    t.add_argument("--data", default="data/processed")
    t.add_argument("--mode", default="AB", choices=["A", "B", "AB"])
    t.add_argument("--out", default="models/xgb_sqli.joblib")
    for parser in (c, t):
        parser.add_argument("--tfidf", choices=list(TFIDF_CONFIGS), default="base",
                            help="TF-IDF cho B/AB: base mặc định, compact là cấu hình đã chốt (#8), short để đối chứng.")
    a = ap.parse_args()
    if a.cmd == "compare":
        compare(a.data, a.modes, a.models, a.out, a.only_baseline, tfidf=a.tfidf)
    else:
        train_xgb(a.data, a.mode, a.out, tfidf=a.tfidf)


if __name__ == "__main__":
    main()
