"""Chấm ngưỡng đã lưu. Mặc định chỉ in validation, --chot chấm test và ghi kết quả cuối MỘT LẦN cho cả dự án."""
import argparse
import math
import re
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score

from sqli.evaluate import auc, metrics_at
from sqli.model_io import load_detector
from sqlidata.loc_srbh import _KHAC, _PASSWD, _SQL, giai_ma
from sqlidata.schema import Sample, read_jsonl, sha256_file

if __package__:
    from . import cham_stress
else:
    import cham_stress

VAL = Path("data/processed/val.jsonl")
TEST = Path("data/processed/test.jsonl")
EXTERNAL = Path("data/external/test_external.csv")
RESULTS = Path("results")
GOLD = RESULTS / "tap_vang_chot.csv"
SHA = {VAL: "a118d4d7", TEST: "0528cda9", EXTERNAL: "1384f371"}
NHAN = {"sqli": 1, "tan_cong_khac": 0, "binh_thuong": 0}
BO_SUNG = re.compile(r"print\(chr\(|\$\{\d+")


def wilson(k, n):
    """Khoảng Wilson hai phía 95%. Không có mẫu thì không ước lượng."""
    if not n:
        return None, None
    z = 1.959963984540054
    p = k / n
    mid = k + z**2 / 2
    delta = z * math.sqrt(k * (1 - p) + z**2 / 4)
    return (0 if k == 0 else (mid - delta) / (n + z**2),
            1 if k == n else (mid + delta) / (n + z**2))


def tan_cong_khac(s: Sample) -> bool:
    """Chỉ dùng cho bảng phụ. Dấu hiệu SQL ở bất kỳ trường nào cũng giữ mẫu."""
    if s.source != "srbh2020" or s.label != 1:
        return False
    query = "&".join(f"{k}={v}" for k, v in s.query)
    fields = [giai_ma(v).lower() for v in (s.path, query, s.body, *s.cookies.values())]
    return (not any(_SQL.search(v) for v in fields)
            and any(_KHAC.search(v) or _PASSWD.search(v) or BO_SUNG.search(v) for v in fields))


def thong_ke(name, df, threshold, *, bo=0):
    row = {"split": name, "n": len(df), "excluded": bo, "threshold": threshold}
    if df.empty:
        return row
    y, scores = df["label"], df["score"]
    m = metrics_at(y, scores, threshold)
    pos, neg = m["tp"] + m["fn"], m["fp"] + m["tn"]
    m["roc_auc"] = auc(y, scores)
    m["pr_auc"] = average_precision_score(y, scores) if pos and neg else None
    if not pos:
        m["recall"] = None
    if not neg:
        m["fpr"] = None
    if m["tp"] + m["fp"] == 0:
        m["precision"] = None
        if not pos:
            m["f1"] = None
    if name in ("test", "test_loc", "vang"):
        m["recall_low"], m["recall_high"] = wilson(m["tp"], pos)
        m["fpr_low"], m["fpr_high"] = wilson(m["fp"], neg)
    if "goc" in df:
        row["khac_nhan"] = int((df["goc"] != y).sum())
    return row | m


def tap_vang(test):
    """Ghép theo ID, không phụ thuộc thứ tự trong CSV."""
    gold = pd.read_csv(GOLD, dtype=str, keep_default_na=False)
    if not {"id", "nhan"} <= set(gold) or gold.empty:
        raise ValueError("Tập vàng cần có dữ liệu và cột id, nhan")
    if gold.id.duplicated().any() or not gold.id.isin(test.id).all():
        raise ValueError("ID tập vàng bị trùng hoặc không thuộc test")
    if not gold.nhan.isin([*NHAN, "khong_ro"]).all():
        raise ValueError("Nhãn vàng không hợp lệ")
    known = gold[gold.nhan != "khong_ro"]
    joined = test.rename(columns={"label": "goc"}).merge(known[["id", "nhan"]], on="id", validate="1:1")
    joined["label"] = joined.nhan.map(NHAN)
    return joined, len(gold) - len(known)


def doc_du_lieu_chot():
    """Kiểm tra đầu vào trước khi giữ chỗ hai file kết quả."""
    samples = read_jsonl(TEST)
    test = pd.DataFrame([{"id": s.id, "label": s.label, "source": s.source, "request": s.raw,
                          "bo": tan_cong_khac(s)} for s in samples])
    gold = tap_vang(test) if GOLD.exists() else None
    external = pd.read_csv(EXTERNAL)
    stress = pd.read_csv(cham_stress.DEFAULT_DATA_PATH)
    if not cham_stress.REQUIRED_COLS <= set(stress) or not {"request", "label"} <= set(external):
        raise ValueError("Thiếu cột trong dữ liệu stress hoặc external")
    for df in (test, external, stress):
        if df.empty or not df.label.isin([0, 1]).all() or df.request.isna().any():
            raise ValueError("Dữ liệu rỗng, sai nhãn hoặc thiếu request")
    return test, gold, external, stress


def cham_chot(det, rows, notes, test, gold, external, stress):
    t = det.threshold
    # Chỉ chấm test một lượt, dùng lại điểm cho mọi tập con và nhãn vàng.
    test["score"] = det.score(test.request)
    removed = int(test.bo.sum())
    rows.append(thong_ke("test", test, t))
    rows.append(thong_ke("test_loc", test[~test.bo], t, bo=removed))
    notes.append(f"test_loc bỏ {removed} mẫu SR-BH nhãn 1 có dấu hiệu tấn công khác và không khớp `_SQL`. "
                 "Đây là phân tích bổ sung, kết quả chính vẫn là test đầy đủ.")
    for source, part in test.groupby("source"):
        rows.append(thong_ke(f"test:{source}", part, t))
    external["score"] = det.score(external.request)
    rows.append(thong_ke("external", external, t))

    if gold is None:
        notes.append("Chưa có tập vàng đã chốt.")
    else:
        data, skipped = gold
        data["score"] = data.id.map(test.set_index("id").score)
        rows.append(thong_ke("vang", data, t, bo=skipped))
        for source, part in data.groupby("source"):
            rows.append(thong_ke(f"vang:{source}", part, t))
        notes.append(f"Tập vàng bỏ {skipped} mẫu khong_ro. Cột lệch đếm nhãn nhị phân khác nhãn gốc. "
                     "Tập vàng lấy có chủ đích từ test, không phải tập độc lập.")

    stress["score"], _ = cham_stress.score_in_batches(det, stress.request.astype(str).tolist())
    rows.append(thong_ke("stress", stress, t))
    kept = stress[stress.nhom != "ma_sql_hop_le"]
    rows.append(thong_ke("stress_khong_ma_sql_hop_le", kept, t, bo=len(stress) - len(kept)))
    stress["vi_tri"] = stress.bien_the.map(cham_stress._extract_vi_tri)
    for field in ("nhom", "vi_tri"):
        for key, part in stress.groupby(field):
            rows.append(thong_ke(f"stress:{field}:{key}", part, t))


def markdown(rows, notes):
    columns = ["split", "n", "excluded", "recall", "precision", "f1", "fpr", "roc_auc", "pr_auc",
               "tp", "fp", "fn", "tn", "khac_nhan"]
    lines = ["# Kết quả chấm mô hình", "", "\n\n".join(notes), "",
             "| Tập | N | Bỏ | Recall | Precision | F1 | FPR | ROC-AUC | PR-AUC | TP | FP | FN | TN | Lệch |",
             "|" + "---|" * len(columns)]

    def fmt(value):
        if pd.isna(value):
            return "—"
        return f"{value:.6f}" if isinstance(value, float) else str(value)

    for row in rows:
        lines.append("| " + " | ".join(fmt(row.get(k)) for k in columns) + " |")
    lines += ["", "Dấu — chỉ số không áp dụng hoặc không xác định. PR-AUC dùng average precision."]
    ci = [r for r in rows if "recall_low" in r]
    if ci:
        lines += ["", "## Khoảng tin cậy Wilson 95%", "", "| Tập | Recall | FPR |", "|---|---|---|"]
        for r in ci:
            bounds = [f"{fmt(r[k + '_low'])} – {fmt(r[k + '_high'])}" for k in ("recall", "fpr")]
            lines.append(f"| {r['split']} | {bounds[0]} | {bounds[1]} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument("--model", type=Path, required=True, help="file .joblib đã huấn luyện")
    ap.add_argument("--chot", action="store_true", help="chấm các tập còn lại và ghi hai file kết quả")
    ap.add_argument("--khong-vang", action="store_true", help="chấp nhận chấm cuối khi không có tập vàng")
    args = ap.parse_args(argv)
    if not args.model.is_file() or args.model.suffix != ".joblib":
        ap.error("Cần file mô hình .joblib có sẵn")
    commit = cham_stress.git_commit_short()
    if args.chot:
        if commit == "unknown":
            ap.error("Không xác định được mã commit")
        base = RESULTS / f"ket_qua_cuoi_{commit}"
        md, csv = base.with_suffix(".md"), base.with_suffix(".csv")
        # Chặn theo mọi commit, không chỉ commit hiện tại: đổi code rồi chấm lại vẫn là nhìn test lần hai.
        cu = sorted(p.name for p in RESULTS.glob("ket_qua_cuoi_*"))
        if cu:
            ap.error(f"Đã có kết quả cuối {cu}, từ chối chấm lại")
        if not GOLD.is_file() and not args.khong_vang:
            ap.error(f"Chưa có {GOLD}. Chốt tập vàng trước, hoặc thêm --khong-vang nếu nhóm quyết định bỏ")
    for path, prefix in SHA.items():
        if not path.is_file() or not sha256_file(path).startswith(prefix):
            ap.error(f"Thiếu hoặc sai SHA-256 của {path} (cần {prefix})")
    det = load_detector(args.model)
    if det.is_baseline or not math.isfinite(det.threshold):
        ap.error("Mô hình hoặc ngưỡng không hợp lệ")
    val = read_jsonl(VAL)
    data = pd.DataFrame({"label": [s.label for s in val], "score": det.score([s.raw for s in val])})
    rows = [thong_ke("val", data, det.threshold)]
    notes = [f"Commit {commit} · `{args.model.name}` · Ngưỡng lưu trong mô hình {float(det.threshold)!r}",
             "Cấu hình: " + ", ".join(f"{k}={det.meta.get(k, '?')}" for k in ("name", "features", "tfidf", "bo_sung"))]
    if not args.chot:
        print(markdown(rows, notes))
        return

    try:
        inputs = doc_du_lieu_chot()
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    RESULTS.mkdir(exist_ok=True)
    # Mở độc quyền trước khi gọi mô hình trên test, kể cả khi hai tiến trình chạy đồng thời.
    with md.open("x", encoding="utf-8") as report_file, csv.open("x", encoding="utf-8", newline="") as table:
        cham_chot(det, rows, notes, *inputs)
        report = markdown(rows, notes)
        pd.DataFrame(rows).to_csv(table, index=False)
        report_file.write(report)
    print(report)


if __name__ == "__main__":
    main()
