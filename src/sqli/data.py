"""Dữ liệu: đọc CSIC 2010 và payload công khai, lọc chỉ giữ SQLi, loại trùng, chia 70/15/15.

Quyết định đã chốt:
- Chỉ SQL Injection. Request thuộc kiểu tấn công khác (XSS, ...) bị LOẠI, không gán nhãn nào.
- Nhãn 0 = bình thường, nhãn 1 = có dấu hiệu SQLi.
- Loại trùng TRƯỚC khi chia tập. Chia stratified 70/15/15.

CẢNH BÁO: bộ lọc "request bất thường nào là SQLi" ở đây dùng luật (looks_like_sqli).
Dùng luật để gán nhãn rồi huấn luyện mô hình có thể khiến mô hình chỉ học lại luật.
Phải kiểm tay một mẫu nhãn (xem docs/TASKS.md, mảng Dữ liệu).

Chạy:  python -m sqli.data prepare --raw data/raw --out data/processed
"""
from __future__ import annotations

import argparse
from pathlib import Path
from urllib.parse import quote

import pandas as pd
from sklearn.model_selection import train_test_split

from . import patterns as P
from .preprocess import normalize_text, prepare, split_requests

SEED = 42


def read_requests(path: str | Path, encoding: str = "latin-1") -> list[str]:
    """Đọc file chứa nhiều request thô (như file CSIC 2010)."""
    return split_requests(Path(path).read_text(encoding=encoding, errors="replace"))


def payload_to_request(payload: str, param: str = "q") -> str:
    """Biến một payload SQLi thành request GET để huấn luyện cùng định dạng."""
    return f"GET /search?{param}={quote(payload.strip(), safe='')} HTTP/1.1"


def read_payloads(path: str | Path) -> list[str]:
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    return [payload_to_request(x) for x in lines if x.strip() and not x.startswith("#")]


def looks_like_sqli(raw: str) -> bool:
    """Bộ lọc nghiêm ngặt: request bất thường nào rõ ràng là SQLi."""
    p = prepare(raw)
    strict = (P.TAUTOLOGY_RE, P.UNION_SELECT_RE, P.TIME_RE, P.STACKED_RE,
              P.INFO_SCHEMA_RE, P.QUOTE_COMMENT_RE)
    if any(rx.search(p.n1) or rx.search(p.n2) or rx.search(p.low) for rx in strict):
        return True
    return len(P.STRONG_KW_RE.findall(p.n2)) >= 2 and ("'" in p.low or '"' in p.low)


def build_dataset(normal: list[str], anomalous: list[str], payloads: list[str]) -> pd.DataFrame:
    rows = [(r, 0, "normal") for r in normal]
    kept = dropped = 0
    for r in anomalous:
        if looks_like_sqli(r):
            rows.append((r, 1, "anomalous_sqli"))
            kept += 1
        else:
            dropped += 1  # kiểu tấn công khác hoặc request lạ: loại khỏi dữ liệu
    rows += [(r, 1, "payload") for r in payloads]
    print(f"[data] bình thường={len(normal)}  bất thường giữ(SQLi)={kept}  "
          f"bất thường loại={dropped}  payload={len(payloads)}")
    return pd.DataFrame(rows, columns=["request", "label", "source"])


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    """Loại request trùng (sau chuẩn hóa) và loại nhóm trùng nhưng khác nhãn."""
    df = df.copy()
    df["_key"] = df["request"].map(normalize_text)
    conflict = df.groupby("_key")["label"].nunique()
    conflict = set(conflict[conflict > 1].index)
    before = len(df)
    df = df[~df["_key"].isin(conflict)].drop_duplicates("_key").drop(columns="_key")
    print(f"[data] loại trùng: {before} -> {len(df)} (xung đột nhãn: {len(conflict)})")
    return df.reset_index(drop=True)


def split(df: pd.DataFrame, ratios=(0.70, 0.15, 0.15), seed: int = SEED):
    """Chia stratified train / val / test."""
    tr, rest = train_test_split(df, test_size=1 - ratios[0], stratify=df["label"], random_state=seed)
    val_share = ratios[1] / (ratios[1] + ratios[2])
    va, te = train_test_split(rest, train_size=val_share, stratify=rest["label"], random_state=seed)
    return tr.reset_index(drop=True), va.reset_index(drop=True), te.reset_index(drop=True)


def load_split(folder: str | Path):
    folder = Path(folder)
    return tuple(pd.read_csv(folder / f"{n}.csv") for n in ("train", "val", "test"))


def prepare_from_raw(raw_dir: str | Path, out_dir: str | Path) -> None:
    """Đọc data/raw -> lọc -> loại trùng -> chia -> ghi data/processed/*.csv.

    Quy ước tên file trong raw_dir (đổi trong hàm này nếu file thật khác):
      *normal*.txt     -> request bình thường (nhãn 0)
      *anomal*.txt     -> request bất thường (chỉ giữ SQLi)
      payloads/*.txt   -> mỗi dòng một payload SQLi
    """
    raw_dir, out_dir = Path(raw_dir), Path(out_dir)
    normal, anomalous, payloads = [], [], []
    for f in sorted(raw_dir.glob("*.txt")):
        name = f.name.lower()
        if "normal" in name:
            normal += read_requests(f)
        elif "anomal" in name:
            anomalous += read_requests(f)
    for f in sorted((raw_dir / "payloads").glob("*.txt")):
        payloads += read_payloads(f)
    if not normal:
        raise SystemExit(f"Không thấy file *normal*.txt trong {raw_dir}. Xem data/README.md.")
    df = dedupe(build_dataset(normal, anomalous, payloads))
    tr, va, te = split(df)
    out_dir.mkdir(parents=True, exist_ok=True)
    for n, d in (("train", tr), ("val", va), ("test", te)):
        d.to_csv(out_dir / f"{n}.csv", index=False)
        print(f"[data] {n}: {len(d)} dòng, SQLi={int(d['label'].sum())} -> {out_dir / (n + '.csv')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare", help="tạo data/processed từ data/raw")
    p.add_argument("--raw", default="data/raw")
    p.add_argument("--out", default="data/processed")
    a = ap.parse_args()
    if a.cmd == "prepare":
        prepare_from_raw(a.raw, a.out)


if __name__ == "__main__":
    main()
