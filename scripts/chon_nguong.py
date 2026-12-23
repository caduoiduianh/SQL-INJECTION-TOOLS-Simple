"""So các cách chọn ngưỡng, CHỈ trên validation (issue #10). Không chấm test.

Chạy: python scripts/chon_nguong.py --model xgb --mode AB --max-features 20000
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from sqli.data import load_split
from sqli.evaluate import best_threshold_at_fpr, metrics_at
from sqli.train import build_pipeline


def theo_nguon(y, s, source, max_fpr=0.02):
    """Ngưỡng giữ FPR <= max_fpr cho từng nguồn, lấy ngưỡng cao nhất (an toàn nhất)."""
    thrs = []
    for src in np.unique(source):
        neg = s[(source == src) & (y == 0)]
        if len(neg):
            q = np.quantile(neg, 1 - max_fpr, method="higher")
            thrs.append(np.nextafter(float(q), np.inf))
    return max(thrs)


CACH = {
    "val_2%": lambda y, s, src: best_threshold_at_fpr(y, s, 0.02),
    "val_1%": lambda y, s, src: best_threshold_at_fpr(y, s, 0.01),
    "theo_nguon_2%": theo_nguon,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed")
    ap.add_argument("--model", default="xgb")
    ap.add_argument("--mode", default="AB", choices=["B", "AB"])
    ap.add_argument("--max-features", type=int, default=20000)
    a = ap.parse_args()

    data = Path(a.data)
    ma_bam = hashlib.sha256((data / "train.jsonl").read_bytes()).hexdigest()[:8]

    tr, va, _ = load_split(data)
    pipe = build_pipeline(a.model, a.mode, tr["label"].values)
    ten_tfidf = "features__B__max_features" if a.mode == "AB" else "features__max_features"
    pipe.set_params(**{ten_tfidf: a.max_features})
    pipe.fit(tr["request"], tr["label"])

    y = va["label"].to_numpy()
    s = pipe.predict_proba(va["request"])[:, 1].astype(float)
    source = va["source"].to_numpy()
    with open(data / "val.jsonl", encoding="utf-8") as f:
        groups = np.array([json.loads(line)["group_id"] for line in f if line.strip()])

    rows = []
    for seed in range(5):
        cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        for phan, (i_chon, i_do) in enumerate(cv.split(s, y, groups)):
            for ten, chon in CACH.items():
                thr = chon(y[i_chon], s[i_chon], source[i_chon])
                r = metrics_at(y[i_do], s[i_do], thr)
                rows.append({"cach": ten, "seed": seed, "phan": phan, "threshold": thr,
                             "fpr": r["fpr"], "recall": r["recall"]})

    res = pd.DataFrame(rows)
    out = Path("results") / f"chon_nguong_{a.model}_{a.mode}_{a.max_features}_{ma_bam}.csv"
    out.parent.mkdir(exist_ok=True)
    res.to_csv(out, index=False)

    print(res.groupby("cach").agg(
        nguong_tb=("threshold", "mean"),
        fpr_tb=("fpr", "mean"),
        fpr_cao_nhat=("fpr", "max"),
        recall_tb=("recall", "mean"),
        recall_thap_nhat=("recall", "min"),
    ).round(4).to_string())
    print(f"train.jsonl: {ma_bam} | đã ghi {out}")


if __name__ == "__main__":
    main()