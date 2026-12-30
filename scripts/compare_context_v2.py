"""Compare commit-tagged stress reports, using validation-selected thresholds only."""
import ast
import re
import sys
from pathlib import Path


def parse(path):
    text = path.read_text(encoding="utf-8-sig")
    rev = re.search(r"Commit:\*\* `([a-f0-9]+)`", text)[1]
    if not path.stem.endswith("_" + rev):
        raise ValueError(f"Commit mismatch: {path}")
    result = {}
    val = next(line for line in text.splitlines() if "Validation " in line)
    if "threshold=" in val:
        result["FPR validation"] = float(re.search(r"FPR=([\d.]+)%", val)[1]) / 100
        result["Recall validation"] = float(re.search(r"recall=([\d.]+)%", val)[1]) / 100
    else:
        metrics = ast.literal_eval(val.split("|", 1)[1].strip())
        result.update({"FPR validation": metrics["fpr"], "Recall validation": metrics["recall"]})
    section = 0
    for line in text.splitlines():
        if line.startswith("## "):
            section = int(line.split()[1].strip("."))
        if not line.startswith("| "):
            continue
        fields = [f.strip() for f in line.strip("|").split("|")]
        if section == 2 and fields[1].startswith("Mô hình"):
            tp, fp, tn, fn = map(int, fields[-4:])
            if fields[0].startswith("Toàn bộ"):
                if tp + fn != 50000 or tn + fp != 50000:
                    raise ValueError("Unexpected stress split")
                result.update({"FPR tổng": fp / (fp + tn), "Recall tổng": tp / (tp + fn),
                               "F1": 2 * tp / (2 * tp + fp + fn), "FP": fp, "FN": fn})
            elif fields[0].startswith("Không gồm"):
                if tn + fp != 47000:
                    raise ValueError("Unexpected benign count")
                result["FPR trừ SQL hợp lệ"] = fp / (fp + tn)
        elif section in (3, 4, 5, 6) and fields[0].startswith("`"):
            key = {3: "Recall nhóm", 4: "FPR nhóm", 5: "Recall vị trí", 6: "FPR vị trí"}[section]
            result[key + " " + fields[0]] = float(fields[2])
    if not {"FP", "FN", "FPR trừ SQL hợp lệ", "FPR nhóm `ky_hieu`"} <= result.keys():
        raise ValueError(f"Incomplete report: {path}")
    return rev, result


def compare(current):
    paths = [current.parent / "cuong_stress_before_cd96a3c.md",
             current.parent / "cuong_stress_context_b14199d.md", current]
    runs = [parse(p) for p in paths]
    base = runs[0][1]
    if any(row.keys() != base.keys() for _, row in runs):
        raise ValueError("Group mismatch")
    lines = ["# Issue 9 — So sánh AB Short trên stress v2", "",
             "Mỗi lần chạy dùng ngưỡng chọn trên validation. Chênh lệch tỷ lệ tính bằng điểm phần trăm.",
             "", "| Chỉ số | " + " | ".join(rev for rev, _ in runs) + " | V2 trừ gốc |",
             "|---|---:|---:|---:|---:|"]
    for key in base:
        vals = [row[key] for _, row in runs]
        delta = vals[-1] - vals[0]
        if key in ("FP", "FN"):
            cells = [str(v) for v in vals] + [f"{delta:+d}"]
        else:
            cells = [f"{v:.3%}" for v in vals] + [f"{100 * delta:+.3f}"]
        lines.append("| " + " | ".join([key, *cells]) + " |")
    lines += ["", "Nguồn", ""] + [f"- `{p.name}`" for p in paths]
    output = current.parent / f"cuong_compare_{runs[-1][0]}.md"
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Comparison", output)


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
