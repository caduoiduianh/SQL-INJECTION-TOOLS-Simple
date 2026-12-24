"""Chạy lại 5 cấu hình XGBoost trên dữ liệu mới, CHỈ chấm validation (issue #8).

    python scripts/so_cau_hinh.py

Mỗi cấu hình xong là ghi ngay vào CSV; dừng giữa chừng thì chạy lại lệnh cũ để làm tiếp.
Không đọc test, external hay stress. Không lưu mô hình.
"""
from __future__ import annotations

import argparse
import hashlib
import platform
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.model_selection import StratifiedGroupKFold

from sqli.evaluate import best_threshold_at_fpr, metrics_at, threshold_by_source
from sqli.train import build_pipeline
from sqlidata.schema import read_jsonl

CAU_HINH = [("A", "base"), ("B", "compact"), ("AB", "base"), ("AB", "short"), ("AB", "compact")]
MAX_FPR, MIN_RECALL = 0.02, 0.99


def doc(path: Path) -> pd.DataFrame:
    df = pd.DataFrame([(s.raw, int(s.label), s.source, s.group_id) for s in read_jsonl(str(path))],
                      columns=["request", "label", "source", "group_id"])
    if set(df["label"]) != {0, 1}:
        raise SystemExit(f"{path}: nhãn phải gồm đủ 0 và 1")
    return df


def do_cheo(y, s, src, groups, seeds=5, phan=5):
    """Chọn ngưỡng theo nguồn trên 4/5 validation, đo trên 1/5 còn lại (cách của #10)."""
    rows = []
    for seed in range(seeds):
        cv = StratifiedGroupKFold(n_splits=phan, shuffle=True, random_state=seed)
        for chon, do in cv.split(s, y, groups):
            r = metrics_at(y[do], s[do], threshold_by_source(y[chon], s[chon], src[chon], MAX_FPR))
            rows.append((r["fpr"], r["recall"]))
    fpr, recall = np.array(rows).T
    return {"cheo_fpr_tb": fpr.mean(), "cheo_fpr_max": fpr.max(), "cheo_fpr_vuot": int((fpr > MAX_FPR).sum()),
            "cheo_recall_tb": recall.mean(), "cheo_recall_min": recall.min()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data/processed")
    ap.add_argument("--out", help="mặc định results/so_cau_hinh_<mã commit>_<mã băm train>.csv")
    a = ap.parse_args()

    data = Path(a.data)
    ma_bam = hashlib.sha256((data / "train.jsonl").read_bytes()).hexdigest()[:8]
    if subprocess.run(["git", "status", "--porcelain", "--", "src"], capture_output=True, text=True).stdout.strip():
        raise SystemExit("src/ có thay đổi chưa commit, số liệu sẽ không khớp mã commit.")
    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    out = Path(a.out or f"results/so_cau_hinh_{commit}_{ma_bam}.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    xong = pd.read_csv(out) if out.exists() else pd.DataFrame()

    tr, va = doc(data / "train.jsonl"), doc(data / "val.jsonl")
    y, src, groups = (va[c].to_numpy() for c in ("label", "source", "group_id"))
    print(f"train {len(tr)} | val {len(va)} | dữ liệu {ma_bam} | commit {commit}", flush=True)

    for i, (mode, tfidf) in enumerate(CAU_HINH, 1):
        ten = "A" if mode == "A" else f"{mode} {tfidf}"
        if len(xong) and ten in set(xong["cau_hinh"]):
            print(f"[{i}/{len(CAU_HINH)}] {ten}: đã có, bỏ qua", flush=True)
            continue
        print(f"[{i}/{len(CAU_HINH)}] {ten}: đang huấn luyện...", flush=True)
        t0 = time.time()
        pipe = build_pipeline("xgb", mode, tr["label"].values, tfidf=tfidf)
        pipe.fit(tr["request"], tr["label"])
        s = pipe.predict_proba(va["request"])[:, 1]
        row = {"cau_hinh": ten}
        for cach, thr in (("nguon", threshold_by_source(y, s, src, MAX_FPR)),
                          ("tong", best_threshold_at_fpr(y, s, MAX_FPR))):
            r = metrics_at(y, s, thr)
            row |= {f"{cach}_{k}": r[k] for k in ("threshold", "recall", "precision", "f1", "fpr", "tp", "fp", "fn", "tn")}
        row |= do_cheo(y, s, src, groups)
        row |= {"giay": round(time.time() - t0), "commit": commit, "du_lieu": ma_bam, "python": platform.python_version(),
                "xgboost": xgboost.__version__, "sklearn": sklearn.__version__}
        xong = pd.concat([xong, pd.DataFrame([row])], ignore_index=True)
        xong.to_csv(out, index=False)
        print(f"    xong sau {row['giay']}s: recall {row['nguon_recall']:.4f}, FPR {row['nguon_fpr']:.4%}", flush=True)

    dat = (xong["nguon_recall"] >= MIN_RECALL) & (xong["nguon_fpr"] <= MAX_FPR)
    bang = xong.assign(dat=dat).sort_values(["dat", "nguon_fpr", "nguon_recall"], ascending=[False, True, False])
    cot = ["cau_hinh", "dat", "nguon_threshold", "nguon_recall", "nguon_fpr", "nguon_f1", "nguon_fp", "nguon_fn",
           "cheo_fpr_tb", "cheo_fpr_max", "cheo_recall_min", "tong_recall", "tong_fpr", "giay"]
    print("\n" + bang[cot].round(5).to_string(index=False))
    if dat.any():
        print(f"\nTheo tiêu chí #24 (recall >= 99%, FPR <= 2% trên validation, lấy FPR thấp nhất): {bang.iloc[0]['cau_hinh']}")
    else:
        print("\nKhông cấu hình nào đạt tiêu chí #24.")
    print(f"Đã ghi {out}. Chưa chấm test.")


if __name__ == "__main__":
    main()
