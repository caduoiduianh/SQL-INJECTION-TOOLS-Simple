"""Chấm mô hình SQLi trên bộ kiểm thử độ bền (CSV) và xuất báo cáo Markdown."""
from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

from sqli.evaluate import report
from sqli.model_io import DEFAULT_MODEL_PATH, load_detector

DEFAULT_DATA_PATH = "data/stress/bo_100k_v2.csv"
REQUIRED_COLS = {"request", "label", "source", "nhom", "bien_the"}


def git_commit_short() -> str:
    """Lấy mã commit ngắn hiện tại; trả về 'unknown' nếu không trong git repo."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip() or "unknown"
    except (subprocess.SubprocessError, OSError):
        return "unknown"


def score_in_batches(det, requests: list[str], batch_size: int = 5000) -> tuple[np.ndarray, float]:
    """Chấm điểm danh sách request theo từng lô và trả về (scores, elapsed_seconds)."""
    n = len(requests)
    scores = np.empty(n, dtype=float)
    t0 = time.perf_counter()
    for start in range(0, n, batch_size):
        end = min(start + batch_size, n)
        scores[start:end] = det.score(requests[start:end])
    return scores, time.perf_counter() - t0


def _extract_vi_tri(bien_the: str) -> str:
    """Tách giá trị vi_tri từ chuỗi bien_the (ví dụ 'vi_tri=get;ma_hoa=url1')."""
    for part in str(bien_the).split(";"):
        if part.startswith("vi_tri="):
            return part.split("=", 1)[1] or "khac"
    return "khac"


def _fmt_overall_row(scope: str, label: str, rep: dict) -> str:
    return (
        f"| {scope} | {label} | {rep['precision']:.4f} | {rep['recall']:.4f} | "
        f"{rep['f1']:.4f} | {rep['fpr']:.4f} | {rep['roc_auc']:.4f} | "
        f"{rep['tp']} | {rep['fp']} | {rep['tn']} | {rep['fn']} |"
    )


def evaluate_stress(df: pd.DataFrame, det, thr_model: float, batch_size: int = 5000, data_label: str = "") -> str:
    """Chấm DataFrame bộ stress và dựng nội dung báo cáo Markdown."""
    missing = REQUIRED_COLS - set(df.columns)
    if missing:
        raise ValueError(f"Thiếu cột bắt buộc trong CSV: {sorted(missing)}")

    work = df.copy()
    scores, elapsed = score_in_batches(det, work["request"].astype(str).tolist(), batch_size=batch_size)
    work["score"] = scores
    work["vi_tri"] = work["bien_the"].map(_extract_vi_tri)
    y = work["label"].astype(int).values
    thr_half = 0.5

    rep_m = report(y, scores, thr_model, max_fpr=0.02)
    rep_h = report(y, scores, thr_half, max_fpr=0.02)

    has_sql_lim = bool((work["nhom"] == "ma_sql_hop_le").any())
    no_sql = work[work["nhom"] != "ma_sql_hop_le"]
    rep_no_m = report(no_sql["label"].astype(int).values, no_sql["score"].values, thr_model, max_fpr=0.02)
    rep_no_h = report(no_sql["label"].astype(int).values, no_sql["score"].values, thr_half, max_fpr=0.02)

    sqli = work[work["label"] == 1]
    benign = work[work["label"] == 0]
    n_total = len(work)
    rate = n_total / elapsed if elapsed > 0 else float("inf")
    commit = git_commit_short()

    lines: list[str] = [
        "# Kết quả kiểm thử độ bền (`cham_stress`)",
        "",
        "## 1. Tổng quan",
        f"- **Commit:** `{commit}`",
        f"- **Mô hình:** `{det.name}` (ngưỡng mô hình = `{thr_model:.6f}`)",
        f"- **Dữ liệu:** `{data_label or '(dataframe)'}` ({n_total} request: nhãn 0 = {len(benign)}, nhãn 1 = {len(sqli)})",
        f"- **Thời gian chấm (lô {batch_size} dòng):** {elapsed:.2f} giây ({rate:.1f} req/s)",
        "",
        "## 2. Kết quả toàn bộ tại 2 ngưỡng (có và không gồm `ma_sql_hop_le`)",
        "",
        "| Phạm vi | Ngưỡng | Precision | Recall | F1 | FPR | ROC-AUC | TP | FP | TN | FN |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        _fmt_overall_row(f"Toàn bộ ({n_total})", f"Mô hình (`{thr_model:.4f}`)", rep_m),
        _fmt_overall_row(f"Toàn bộ ({n_total})", "`0.5000`", rep_h),
    ]
    if has_sql_lim:
        lines.append(_fmt_overall_row(f"Không gồm `ma_sql_hop_le` ({len(no_sql)})", f"Mô hình (`{thr_model:.4f}`)", rep_no_m))
        lines.append(_fmt_overall_row(f"Không gồm `ma_sql_hop_le` ({len(no_sql)})", "`0.5000`", rep_no_h))
        sql_lim = benign[benign["nhom"] == "ma_sql_hop_le"]
        fpr_lim_m = float((sql_lim["score"] >= thr_model).mean())
        fpr_lim_h = float((sql_lim["score"] >= thr_half).mean())
        lines += [
            "",
            f"> **Báo cáo riêng nhóm `ma_sql_hop_le` (giới hạn đã biết, {len(sql_lim)} mẫu):** "
            f"FPR @ `{thr_model:.4f}` = `{fpr_lim_m:.4f}`, FPR @ `0.5000` = `{fpr_lim_h:.4f}`, "
            f"điểm TB = `{sql_lim['score'].mean():.4f}`.",
        ]

    lines += [
        "",
        "## 3. Recall theo từng `nhom` có nhãn 1",
        "",
        f"| nhom (nhãn 1) | Số mẫu | Recall @ {thr_model:.4f} | Recall @ 0.5000 | Điểm TB |",
        "|---|---:|---:|---:|---:|",
    ]
    for val, g in sqli.groupby("nhom"):
        r_m = float((g["score"] >= thr_model).mean())
        r_h = float((g["score"] >= thr_half).mean())
        lines.append(f"| `{val}` | {len(g)} | {r_m:.4f} | {r_h:.4f} | {g['score'].mean():.4f} |")

    lines += [
        "",
        "## 4. FPR theo từng `nhom` có nhãn 0",
        "",
        f"| nhom (nhãn 0) | Số mẫu | FPR @ {thr_model:.4f} | FPR @ 0.5000 | Điểm TB | Ghi chú |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for val, g in benign.groupby("nhom"):
        f_m = float((g["score"] >= thr_model).mean())
        f_h = float((g["score"] >= thr_half).mean())
        note = "Giới hạn đã biết (câu SQL hoàn chỉnh)" if val == "ma_sql_hop_le" else ""
        lines.append(f"| `{val}` | {len(g)} | {f_m:.4f} | {f_h:.4f} | {g['score'].mean():.4f} | {note} |")

    lines += [
        "",
        "## 5. Recall theo `vi_tri` (nhãn 1)",
        "",
        f"| vi_tri | Số mẫu | Recall @ {thr_model:.4f} | Recall @ 0.5000 | Điểm TB |",
        "|---|---:|---:|---:|---:|",
    ]
    for val, g in sqli.groupby("vi_tri"):
        r_m = float((g["score"] >= thr_model).mean())
        r_h = float((g["score"] >= thr_half).mean())
        lines.append(f"| `{val}` | {len(g)} | {r_m:.4f} | {r_h:.4f} | {g['score'].mean():.4f} |")

    lines += [
        "",
        "## 6. FPR theo `vi_tri` (nhãn 0)",
        "",
        f"| vi_tri | Số mẫu | FPR @ {thr_model:.4f} | FPR @ 0.5000 | Điểm TB |",
        "|---|---:|---:|---:|---:|",
    ]
    for val, g in benign.groupby("vi_tri"):
        f_m = float((g["score"] >= thr_model).mean())
        f_h = float((g["score"] >= thr_half).mean())
        lines.append(f"| `{val}` | {len(g)} | {f_m:.4f} | {f_h:.4f} | {g['score'].mean():.4f} |")

    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", default=DEFAULT_MODEL_PATH, help="Đường dẫn file mô hình (.joblib)")
    ap.add_argument("--data", default=DEFAULT_DATA_PATH, help="Đường dẫn file CSV bộ kiểm thử độ bền")
    ap.add_argument("--threshold", type=float, default=None, help="Ngưỡng đánh giá (mặc định lấy từ mô hình)")
    ap.add_argument("--out", default=None, help="Đường dẫn file .md để ghi kết quả")
    ap.add_argument("--batch-size", type=int, default=5000, help="Kích thước lô chấm điểm")
    args = ap.parse_args()

    det = load_detector(args.model)
    thr_model = float(det.threshold if args.threshold is None else args.threshold)
    df = pd.read_csv(args.data)
    md = evaluate_stress(df, det, thr_model=thr_model, batch_size=args.batch_size, data_label=str(args.data))
    print(md)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
        print(f"Đã ghi {out_path}")


if __name__ == "__main__":
    main()
