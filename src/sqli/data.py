"""Đọc dữ liệu cho phần đặc trưng / huấn luyện / giao diện.

Dữ liệu THẬT được dựng bằng khối dữ liệu `sqlidata` (của R1), không phải bằng module này:

    python -m sqlidata.build --csic-dir data/raw/csic2010 --httpparams ... --srbh ... \
        --hardneg 4000 --out data/processed

Kết quả là data/processed/{train,val,test}.jsonl (chia 60/20/20 theo cụm, đã loại trùng gần đúng,
đã xóa dấu vân tay nguồn). `load_split` đọc các file đó thành DataFrame với cột
`request` (request thô), `label` (0/1), `source`, `attack_family`.

`load_split` vẫn đọc được thư mục chứa train/val/test.csv (dữ liệu giả trong data/sample).

Lệnh của module này:
    python -m sqli.data external --payloads data/raw/payloads --out data/processed/test_external.csv
        -> tập test từ NGUỒN KHÁC (danh sách payload công khai), compare tự đánh giá thêm trên đó.

Các hàm dedupe / split / looks_like_sqli cũ chỉ còn dùng cho dữ liệu giả và kiểm thử.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import quote

import pandas as pd
from sklearn.model_selection import train_test_split

from . import patterns as P
from .preprocess import normalize_text, prepare

SEED = 42


def payload_to_request(payload: str, param: str = "q") -> str:
    """Biến một payload SQLi thành request GET để huấn luyện cùng định dạng."""
    return f"GET /search?{param}={quote(payload.strip(), safe='')} HTTP/1.1"


_SQL_QUOTE_RE = re.compile(r"['\"`]")
_SQL_OP_RE = re.compile(r"\b(?:or|and)\b|=|\|\||!=|<>", re.I)
_SQL_EXTRA_KW_RE = re.compile(
    r"\b(?:pg_sleep|extractvalue|updatexml|convert|cast|order\s+by|group\s+by|"
    r"declare|create\s+table|alter\s+table|randomblob)\b",
    re.I,
)
_SQL_COMMENT_RE = re.compile(r"--|#|/\*")


def has_sql_syntax(payload: str) -> bool:
    """Kiểm tra payload có chứa cú pháp SQL thật (nháy, toán tử, từ khóa, comment)."""
    s = payload.strip()
    if not s:
        return False
    p = prepare(s)
    for txt in (p.decoded, p.n1, p.n2):
        if (
            _SQL_QUOTE_RE.search(txt)
            or _SQL_OP_RE.search(txt)
            or P.STRONG_KW_RE.search(txt)
            or _SQL_EXTRA_KW_RE.search(txt)
            or P.INFO_SCHEMA_RE.search(txt)
            or P.HEX_RE.search(txt)
            or _SQL_COMMENT_RE.search(txt)
        ):
            return True
    return False


def filter_payload_dir(
    payload_dir: str | Path,
    skip_names: tuple[str, ...] = ("NoSQL.txt", "LICENSE", "README.md"),
) -> dict:
    """Đọc và lọc tất cả file .txt hoặc không đuôi trong thư mục payload, trả về thống kê."""
    root = Path(payload_dir)
    kept: list[tuple[str, str]] = []
    dropped: list[tuple[str, str]] = []
    by_file: dict[str, dict[str, int]] = {}
    total_raw = 0

    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name in skip_names or path.suffix not in (".txt", ""):
            continue
        rel = str(path.relative_to(root))
        lines = [
            ln.strip()
            for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        f_kept = [(ln, rel) for ln in lines if has_sql_syntax(ln)]
        f_drop = [(ln, rel) for ln in lines if not has_sql_syntax(ln)]
        kept.extend(f_kept)
        dropped.extend(f_drop)
        total_raw += len(lines)
        by_file[rel] = {"total": len(lines), "kept": len(f_kept), "dropped": len(f_drop)}

    return {
        "total_raw": total_raw,
        "kept": kept,
        "dropped": dropped,
        "by_file": by_file,
    }


def print_filter_stats(payload_dir: str | Path) -> dict:
    """In thống kê lọc payload: tổng trước/sau, theo file nguồn và 20 ví dụ bị loại."""
    res = filter_payload_dir(payload_dir)
    uniq_before = len(dict.fromkeys(p for p, _ in res["kept"] + res["dropped"]))
    uniq_after = len(dict.fromkeys(p for p, _ in res["kept"]))
    print(f"Tổng payload trước: {res['total_raw']} (duy nhất: {uniq_before})")
    print(f"Tổng payload sau  : {len(res['kept'])} (duy nhất: {uniq_after})")
    print(f"Tổng bị loại      : {len(res['dropped'])}")
    print("\nSố bị loại theo file nguồn:")
    for rel, st in res["by_file"].items():
        if st["dropped"] > 0:
            print(f"  {rel}: {st['dropped']}/{st['total']} (giữ {st['kept']})")
    print("\n20 ví dụ bị loại:")
    for i, (p, rel) in enumerate(res["dropped"][:20], 1):
        print(f"  {i:2d}. [{rel}] {p!r}")
    return res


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


COLUMNS = ["request", "label", "source", "attack_family"]


def read_jsonl_frame(path: str | Path) -> pd.DataFrame:
    """Đọc một file JSONL của sqlidata thành DataFrame (request = raw đã scrub)."""
    from sqlidata.schema import read_jsonl  # nhập trễ: dữ liệu giả không cần datasketch

    rows = [(s.raw, int(s.label), s.source, s.attack_family) for s in read_jsonl(str(path))]
    df = pd.DataFrame(rows, columns=COLUMNS)
    bad = set(df["label"].unique()) - {0, 1}
    if bad:
        raise ValueError(f"{path}: có nhãn ngoài 0/1: {bad} (other_attack không được vào train/val/test)")
    return df


def _read_any(folder: Path, name: str) -> pd.DataFrame | None:
    if (folder / f"{name}.jsonl").exists():
        return read_jsonl_frame(folder / f"{name}.jsonl")
    if (folder / f"{name}.csv").exists():
        df = pd.read_csv(folder / f"{name}.csv")
        for c in ("source", "attack_family"):
            if c not in df:
                df[c] = ""
        return df.fillna({"source": "", "attack_family": ""})
    return None


def load_split(folder: str | Path):
    """Trả về (train, val, test). Ưu tiên *.jsonl (dữ liệu thật), nếu không có thì *.csv."""
    folder = Path(folder)
    out = tuple(_read_any(folder, n) for n in ("train", "val", "test"))
    if any(d is None for d in out):
        raise SystemExit(f"Thiếu train/val/test (.jsonl hoặc .csv) trong {folder}. Xem data/README.md.")
    return out


def load_external(folder: str | Path) -> pd.DataFrame | None:
    """Tập test từ nguồn khác (test_external.jsonl/.csv) nếu có."""
    return _read_any(Path(folder), "test_external")


def build_external(payload_dir: str | Path, out: str | Path) -> pd.DataFrame:
    """Biến các danh sách payload công khai (mỗi dòng một payload) thành tập test ngoài, nhãn 1."""
    skip_names = {"NoSQL.txt", "LICENSE", "README.md"}
    sql_filter = globals().get("has_sql_syntax")
    rows = []
    for f in sorted(Path(payload_dir).rglob("*")):
        if not f.is_file() or f.name in skip_names or f.suffix not in (".txt", ""):
            continue
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        for raw_line in lines:
            s = raw_line.strip()
            if not s or s.startswith("#"):
                continue
            if sql_filter is not None and not sql_filter(s):
                continue
            rows.append((payload_to_request(s), 1, "payload:" + f.stem, ""))
    if not rows:
        raise SystemExit(f"Không thấy file payload nào trong {payload_dir}")
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["_k"] = df["request"].map(normalize_text)
    df = df.drop_duplicates("_k").drop(columns="_k").reset_index(drop=True)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"[data] test ngoài: {len(df)} payload SQLi (đã bỏ trùng) -> {out}")
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("external", help="tạo tập test từ danh sách payload công khai")
    e.add_argument("--payloads", default="data/raw/payloads")
    e.add_argument("--out", default="data/processed/test_external.csv")
    fp = sub.add_parser("filter-payloads", help="lọc và in thống kê danh sách payload công khai")
    fp.add_argument("--payloads", default="data/raw/payloads")
    a = ap.parse_args()
    if a.cmd == "external":
        build_external(a.payloads, a.out)
    elif a.cmd == "filter-payloads":
        print_filter_stats(a.payloads)


if __name__ == "__main__":
    main()
