"""Huấn luyện và so sánh thuật toán.

Hai lệnh:
  python -m sqli.train compare   --data data/processed --modes A B AB
      -> thi các thuật toán + baseline trên cùng tập test, ghi results/compare.csv
  python -m sqli.train train-xgb --data data/processed --mode ABC --tfidf compact --bo-sung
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
from .bo_sung import tao_bo_sung
from .data import load_external, load_split
from .evaluate import meets_targets, report, threshold_by_source
from .features import TFIDF_CONFIGS, build_features
from .model_io import save_model
from .models import MODEL_NAMES, NEEDS_SCALE, make_model

MAX_FPR = 0.02


def build_pipeline(model: str, mode: str, y_train, *, tfidf: str = "base", seed: int = 42) -> Pipeline:
    feats = build_features(mode, scale=NEEDS_SCALE[model], tfidf=tfidf)
    return Pipeline([("features", feats), ("clf", make_model(model, y_train, seed=seed))])


def _row(name, mode, split, rep, fit_s=None):
    return {"model": name, "features": mode, "split": split, **{
        k: rep[k] for k in ("threshold", "precision", "recall", "f1", "fpr", "roc_auc", "pr_auc", "recall_at_fpr")},
        "fit_seconds": fit_s}


def them_bo_sung(tr: pd.DataFrame, data_dir: str) -> pd.DataFrame:
    """Nối mẫu bổ sung (bo_sung.py) vào train. Chỉ lấy giá trị từ chính train.jsonl."""
    path = Path(data_dir) / "train.jsonl"
    if not path.exists():
        raise SystemExit(f"--bo-sung cần {path} (dữ liệu CSV không dùng được)")
    bs = tao_bo_sung(path)
    print(f"[bổ sung] thêm {len(bs)} mẫu vào train: {bs['label'].value_counts().to_dict()}", flush=True)
    return pd.concat([tr, bs], ignore_index=True)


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


def compare(data_dir: str, modes, models, out: str, only_baseline: bool = False, *, tfidf: str = "base",
            bo_sung: bool = False, chi_val: bool = False, seeds=(42,)):
    tr, va, te = load_split(data_dir)
    if bo_sung:
        tr = them_bo_sung(tr, data_dir)
    parts = [("val", va)]  # hàng val dùng để chọn mô hình, không chọn trên test
    if not chi_val:
        parts += eval_parts(te, load_external(data_dir))
    rows = []

    base = RuleBaseline()
    # Baseline chọn ngưỡng trên cùng tập validation như mô hình ML (trước đây cố định 0.5).
    base_thr = threshold_by_source(va["label"], base.score(va["request"]),
                                   va["source"], MAX_FPR)
    for split_name, d in parts:
        s = base.score(d["request"])
        rows.append(_row("baseline-luật", "-", split_name, report(d["label"], s, base_thr, MAX_FPR)))


    if not only_baseline:
        for seed in seeds:
            for mode in modes:
                for m in models:
                    t0 = time.time()
                    pipe = build_pipeline(m, mode, tr["label"].values, tfidf=tfidf, seed=seed)
                    pipe.fit(tr["request"], tr["label"])
                    fit_s = round(time.time() - t0, 1)
                    sv = pipe.predict_proba(va["request"])[:, 1]
                    thr = threshold_by_source(va["label"], sv, va["source"], MAX_FPR)  # chọn trên VAL
                    for split_name, d in parts:
                        s = pipe.predict_proba(d["request"])[:, 1]
                        row = _row(m, mode, split_name, report(d["label"], s, thr, MAX_FPR), fit_s)
                        rows.append(row | {"seed": seed})
                    Path(out).parent.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(rows).to_csv(out, index=False)  # ghi dần, dừng giữa chừng không mất kết quả
                    print(f"[compare] xong {m} / {mode} / seed {seed} ({fit_s}s)", flush=True)

    res = pd.DataFrame(rows)
    res["tfidf"] = res["features"].map({m: tfidf for m in ("B", "AB", "ABC")}).fillna("-")
    res["bo_sung"] = [bo_sung and f != "-" for f in res["features"]]
    # recall_at_fpr là chỉ số oracle; không chọn mô hình dựa trên các hàng test.
    print("[compare] Lưu ý: recall_at_fpr là chỉ số oracle theo từng split; "
          "recall/fpr dùng threshold cố định từ validation.")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(out, index=False)
    cot = ["precision", "recall", "f1", "fpr", "roc_auc", "pr_auc"]
    tong_hop = res.groupby(["model", "features", "split"])[cot].agg(["mean", "std"])
    tong_hop.to_csv(Path(out).with_name(Path(out).stem + "_tong_hop.csv"))
    show = res.copy()
    for c in ("precision", "recall", "f1", "fpr", "roc_auc", "pr_auc", "recall_at_fpr"):
        show[c] = show[c].round(4)
    print(show.drop(columns=["threshold"]).to_string(index=False))
    print(f"\nĐã ghi {out}")
    return res


def train_xgb(data_dir: str, mode: str, out: str, *, tfidf: str = "base",
              bo_sung: bool = False, chi_val: bool = False):
    tr, va, te = load_split(data_dir)
    if bo_sung:
        tr = them_bo_sung(tr, data_dir)
    pipe = build_pipeline("xgb", mode, tr["label"].values, tfidf=tfidf)
    pipe.fit(tr["request"], tr["label"])
    sv = pipe.predict_proba(va["request"])[:, 1]
    thr = threshold_by_source(va["label"], sv, va["source"], MAX_FPR)
    meta = {"name": f"XGBoost ({mode})", "features": mode, "threshold_chosen_on": "val",
            "threshold_method": "theo_nguon",
            "max_fpr": MAX_FPR, "bo_sung": bo_sung, "val": report(va["label"], sv, thr, MAX_FPR)}
    if not chi_val:
        rep = report(te["label"], pipe.predict_proba(te["request"])[:, 1], thr, MAX_FPR)
        meta |= {"test": rep, "targets_met": meets_targets(rep)}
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
    c.add_argument("--seeds", nargs="+", type=int, default=[42],
                   help="danh sách seed, ví dụ: --seeds 42 1 2 3 4 (không phải số lượng)")
    t = sub.add_parser("train-xgb")
    t.add_argument("--data", default="data/processed")
    t.add_argument("--mode", default="AB", choices=["A", "B", "AB", "C", "ABC"])
    t.add_argument("--out", default="models/xgb_sqli.joblib")
    for parser in (c, t):
        parser.add_argument("--tfidf", choices=list(TFIDF_CONFIGS), default="base",
                            help="TF-IDF cho B/AB: base mặc định, compact là cấu hình đã chốt (#8), short để đối chứng.")
        parser.add_argument("--bo-sung", action="store_true",
                            help="thêm mẫu cookie/JSON cấy lại từ train (bo_sung.py), đã chốt ở #9")
        parser.add_argument("--chi-val", action="store_true",
                            help="chỉ chấm validation. Dùng khi chạy thử, để không nhìn test trước lúc chốt")
    a = ap.parse_args()
    if a.cmd == "compare":
        compare(a.data, a.modes, a.models, a.out, a.only_baseline, tfidf=a.tfidf,
                bo_sung=a.bo_sung, chi_val=a.chi_val, seeds=a.seeds)
    else:
        train_xgb(a.data, a.mode, a.out, tfidf=a.tfidf, bo_sung=a.bo_sung, chi_val=a.chi_val)


if __name__ == "__main__":
    main()
