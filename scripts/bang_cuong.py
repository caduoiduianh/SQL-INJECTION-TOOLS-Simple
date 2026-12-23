"""Generate a Markdown table on stdout using the validation CSV for a commit."""
import csv
import re
import sys
from pathlib import Path

if len(sys.argv) != 2 or not re.fullmatch("[0-9a-f]{7,40}", sys.argv[1]):
    raise SystemExit("python scripts/bang_cuong.py <commit>")
commit = sys.argv[1]
path = Path("results") / f"cuong_dactrung_{commit}.csv"
with path.open(encoding="utf-8") as source:
    rows = list(csv.DictReader(source))
if len(rows) != 18 or any(r["commit"] != commit or r["split"] != "val" for r in rows):
    raise SystemExit("Kiểm tra lại nguồn số liệu.")
print(f"\n## So sánh validation · {commit}\n\nNguồn `{path.as_posix()}`\n")
print("| Model | Nhóm | Cấu hình | Ngưỡng | Recall | FPR | F1 | Đạt FPR |")
print("|---|---|---|---:|---:|---:|---:|---|")
for row in rows:
    values = [row[k] for k in ("model", "mode", "config")]
    values += [format(float(row[k]), ".6f") for k in ("threshold", "recall", "fpr", "f1")]
    values.append("Có" if float(row["fpr"]) <= 0.02 else "Không")
    print("| " + " | ".join(values) + " |")
