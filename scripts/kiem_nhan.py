"""Lấy mẫu, kiểm tra và tổng hợp phiếu #5. Chạy python -m scripts.kiem_nhan."""
import argparse
import csv
import hashlib
import json
import math
import random
from pathlib import Path

from scripts.tap_vang import labels, write_csv

GROUPS = (("other_attack", "csic2010", -1), ("val", "httpparams", 1), ("val", "httpparams", 0))
SHEET = "kiem_tra.csv"


def sample(folder):
    files = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["files"]
    pools = {key: [] for key in GROUPS}
    for split in ("other_attack", "val"):
        path = folder / f"{split}.jsonl"
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for line in f:
                digest.update(line)
                row = json.loads(line)
                key = (split, row["source"], row["label"])
                if key in pools:
                    pools[key].append(row)
        if digest.hexdigest() != files[path.name]:
            raise ValueError(f"{path.name} khác manifest")
    rows = []
    for (_, source, label), pool in pools.items():
        pool.sort(key=lambda r: r["id"])
        rows.extend(random.Random(f"20261223:{source}:{label}").sample(pool, 50))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Trùng ID trong mẫu")
    random.Random(20261223).shuffle(rows)
    return rows


def prepare(out, rows):
    out.mkdir(parents=True, exist_ok=False)
    write_csv(out / SHEET, ["id", "raw", "review_label", "ghi_chu"],
              ((r["id"], r["raw"], "", "") for r in rows))
    write_csv(out / "doi_chieu.csv", ["id", "source", "original_label", "split"],
              ((r["id"], r["source"], r["label"], r["split"]) for r in rows))


def upper95(k, n):
    """Cận trên một phía Clopper–Pearson cho k bất đồng trên n mẫu."""
    if k == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(55):
        p = (lo + hi) / 2
        cdf = sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k + 1))
        if cdf > 0.05:
            lo = p
        else:
            hi = p
    return hi


def report(rows, answers):
    for split, source, label in GROUPS:
        ids = [r["id"] for r in rows if (r["split"], r["source"], r["label"]) == (split, source, label)]
        # CSIC -1 nghĩa là ngoài SQLi. Phiếu chỉ hỏi có SQLi hay không.
        diff = sorted(i for i in ids if answers[i] != int(label == 1))
        k, n = len(diff), len(ids)
        print(f"{source} ({split}, {label}) | {k}/{n} bất đồng | {k/n:.2%} | cận trên 95% {upper95(k,n):.2%}")
        if diff:
            print("ID cần phân xử:", ", ".join(diff))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "check", "score"])
    parser.add_argument("--data", type=Path, default=Path("data/processed"))
    parser.add_argument("--out", type=Path, default=Path("data/gold/issue-5"))
    args = parser.parse_args()
    try:
        rows = sample(args.data)
        if args.action == "prepare":
            prepare(args.out, rows)
        else:
            answers = labels(args.out / SHEET, "review_label", rows, allow_blank=args.action == "check")
            print(f"{SHEET}: {len(answers)}/{len(rows)}")
            if args.action == "score":
                report(rows, answers)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
