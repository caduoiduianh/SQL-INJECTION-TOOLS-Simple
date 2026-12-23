"""Issue 8: fit on train, rank on validation. Run from repository root."""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sqli.data import _read_any  # noqa: E402
from sqli.evaluate import best_threshold_at_fpr, metrics_at  # noqa: E402
from sqli.features import FEATURE_NAMES, build_features  # noqa: E402
from sqli.models import NEEDS_SCALE, make_model  # noqa: E402

CONFIGS = [
    ("base", (2, 5), 50000, 2),
    ("short", (1, 3), 20000, 1),
    ("long", (3, 6), 100000, 5),
    ("compact", (2, 5), 20000, 2),
]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="Smoke test only. No results saved.")
    args = parser.parse_args()
    data = ROOT / "data" / ("sample" if args.sample else "processed")
    train, val = [_read_any(data, name) for name in ("train", "val")]
    for name, frame in (("train", train), ("val", val)):
        if frame is None or not {"label", "request"} <= set(frame):
            raise SystemExit(f"Thiếu {name}.jsonl hoặc {name}.csv với request, label trong {data}")
        if set(frame.label) != {0, 1} or frame.request.isna().any():
            raise SystemExit(f"Kiểm tra nhãn 0/1 và request bị thiếu trong {name}")
    commit = "SAMPLE" if args.sample else git("rev-parse", "--short", "HEAD")
    if not args.sample:
        if git("status", "--porcelain", "--", "src", "scripts/cuong_dactrung.py"):
            raise SystemExit("Commit script và các thay đổi src trước để số liệu khớp mã commit.")
        out = ROOT / "results"
        out.mkdir(exist_ok=True)
        scores = out / f"cuong_dactrung_{commit}.csv"
        weights = out / f"cuong_importance_{commit}.csv"
        if scores.exists() or weights.exists():
            raise SystemExit("Đã có kết quả cho commit này. Kiểm tra trước khi chạy lại.")
    rows, details = [], []
    y = train.label.to_numpy()
    for mode in ("A", "B", "AB"):
        for config, gram, limit, minimum in (CONFIGS[:1] if mode == "A" else CONFIGS):
            for model in ("logreg", "xgb"):
                features = build_features(mode, scale=NEEDS_SCALE[model], max_tfidf=limit)
                if "B" in mode:
                    vectorizer = features if mode == "B" else dict(features.transformer_list)["B"]
                    vectorizer.set_params(ngram_range=gram, min_df=minimum)
                clf = make_model(model, y)
                clf.fit(features.fit_transform(train.request, y), y)
                proba = clf.predict_proba(features.transform(val.request))[:, 1]
                threshold = best_threshold_at_fpr(val.label, proba, 0.02)
                metrics = metrics_at(val.label, proba, threshold)
                key = dict(commit=commit, split="val", model=model, mode=mode,
                           config=config if mode != "A" else "hand")
                params = dict(ngram=f"{gram[0]}-{gram[1]}", max_features=limit, min_df=minimum)
                rows.append({**key, **(params if mode != "A" else {}), **metrics,
                             "eligible": metrics["fpr"] <= 0.02})
                w = clf.coef_[0] if model == "logreg" else clf.feature_importances_
                offset = len(FEATURE_NAMES) if "A" in mode else 0
                indices = list(range(offset))
                if "B" in mode:
                    indices.extend((offset + np.argsort(-np.abs(w[offset:]))[:15]).tolist())
                for i in indices:
                    # Never write raw request fragments to a shareable CSV.
                    feature = FEATURE_NAMES[i] if i < offset else f"ngram_index_{i-offset}"
                    details.append({**key, "feature": feature, "weight": float(w[i])})
                print(mode, key["config"], model, "OK", flush=True)
                del features, clf
    table = pd.DataFrame(rows).sort_values(
        ["eligible", "recall", "fpr", "f1"], ascending=[False, False, True, False])
    print(table[["commit", "model", "mode", "config", "recall", "fpr", "f1", "eligible"]].to_string(index=False))
    if not args.sample:
        table.to_csv(scores, index=False)
        pd.DataFrame(details).to_csv(weights, index=False)
        print(scores, weights, sep="\n")


if __name__ == "__main__":
    main()
