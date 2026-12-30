"""Run from repository root with PYTHONPATH=src. No held-out test access."""
from pathlib import Path
import subprocess
import sys

from sqli.data import read_jsonl_frame
from sqli.evaluate import best_threshold_at_fpr, metrics_at
from sqli.context_v2 import augment_v2
from sqli.model_io import save_model
from sqli.train import build_pipeline


def fit(train, val):
    train = augment_v2(train, val)
    print("Training rows", len(train), flush=True)
    pipe = build_pipeline("xgb", "AB", train.label.values, tfidf="short")
    pipe.fit(train.request, train.label)
    scores = pipe.predict_proba(val.request)[:, 1]
    threshold = float(best_threshold_at_fpr(val.label, scores, 0.02))
    metrics = metrics_at(val.label, scores, threshold)
    if not 0 <= threshold <= 1 or not 0 <= metrics["fpr"] <= 0.02:
        raise ValueError("Invalid validation operating point")
    return pipe, threshold, metrics


def main():
    rev = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "src", "scripts"], check=True)
    subprocess.run(["git", "ls-files", "--error-unmatch", "src/sqli/context_v2.py",
                    "scripts/cuong9_context_v2.py"], check=True)
    dest = Path(f"models/cuong_ab_short_context_v2_{rev}.joblib")
    report = Path(f"results/cuong_stress_context_v2_{rev}.md")
    stress = Path("data/stress/bo_100k_v2.csv")
    for name in ("cuong_stress_before_cd96a3c.md", "cuong_stress_context_b14199d.md"):
        if not (report.parent / name).is_file():
            raise FileNotFoundError(name)
    if not stress.is_file():
        raise FileNotFoundError(stress)
    if report.exists() or dest.exists():
        raise FileExistsError("Existing output for this commit")
    print("Training AB Short with extra benign contexts", rev, flush=True)
    pipe, thr, metrics = fit(read_jsonl_frame("data/processed/train.jsonl"),
                             read_jsonl_frame("data/processed/val.jsonl"))
    print("Validation", metrics, flush=True)
    meta = dict(name="XGBoost AB Short context v2", features="AB", tfidf="short",
                commit=rev, threshold_chosen_on="val", max_fpr=0.02, validation=metrics)
    dest.parent.mkdir(exist_ok=True)
    save_model(pipe, thr, meta, str(dest))
    subprocess.run([sys.executable, "-X", "utf8", "scripts/cham_stress.py",
                    "--model", str(dest), "--data", str(stress), "--out", str(report)], check=True)
    with report.open("a", encoding="utf-8") as stream:
        stream.write(f"\n\nValidation (AB Short context v2, {rev}) | {metrics}\n")
    subprocess.run([sys.executable, "scripts/compare_context_v2.py", str(report)], check=True)
    print("DONE", report)


if __name__ == "__main__":
    main()
