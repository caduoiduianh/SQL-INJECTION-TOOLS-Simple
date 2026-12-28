"""Lấy mẫu mù cho #7 và đối chiếu hai phiếu sau khi gán độc lập."""
import argparse
import csv
import hashlib
import json
import lzma
import random
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote_plus

TEST = Path("data/processed/test.jsonl.xz")
SHA256 = "0528cda9ec17877f01c71b4f73d1c5e47e0cd6b5b1fbaa38901053bbb48e835c"
SEED = 20261223
R1 = "r1_annotations.csv"
R2 = "r2_blind_150.csv"


def bucket(row):
    """Chỉ phân tầng để lấy mẫu. Không suy ra nhãn vàng."""
    family = row["attack_family"]
    if family == "aug:do_cot":
        return "chen_ky_tu" if re.search(r"/\*\*/|%00", unquote_plus(row["raw"])) else "do_cot"
    if row["source"] == "srbh2020":
        path = unquote_plus(row["path"]).strip().lower()
        if not re.search(r"\b(?:select|sleep|union)\b", path) and re.search(
            r"""(?:^|/)\d*['"]\)?(?:/|$)|\b(?:and|or)\b.{0,10}(?:=|['"])(?:$|/)""", path
        ):
            return "duong_dan"
    if row["source"] == "httpparams":
        text = unquote_plus(row["raw"]).lower()
        if re.search(r"0x[0-9a-f]{6,}", text):
            return "hex"
        if re.search(r"\b(?:char|chr)\(\d+", text):
            return "ma_ky_tu"
    return family


QUOTAS = {
    "bien": {"csic_anom:sqli:probe": 20, "aug:dau_nhay_sau_so": 30, "do_cot": 50,
             "duong_dan": 50, "hardneg:van_ban_tu_do": 50},
    "lam_roi": {"chen_ky_tu": 50, "hex": 75, "ma_ky_tu": 75},
    "binh_thuong_kho": {"hardneg:ten_dau_nhay": 50, "hardneg:ten_sach_dau_nhay": 50,
                        "hardneg:tieng_viet_or": 50, "hardneg:tu_khoa_sql_vo_hai": 50},
}


def sample():
    with lzma.open(TEST) as f:
        data = f.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Sai phiên bản test của PR #44")
    rows = [json.loads(line) for line in data.splitlines()]
    if len(rows) != 25932 or any(r["split"] != "test" for r in rows):
        raise ValueError("Tập test không hợp lệ")
    pools = {}
    for r in rows:
        pools.setdefault(bucket(r), []).append(r)

    rng = random.Random(SEED)
    selected, cross, strata = [], [], {}
    for name, quotas in QUOTAS.items():
        block = []
        for code, n in quotas.items():
            pool = sorted(pools[code], key=lambda r: r["id"])
            rng.shuffle(pool)
            # Ưu tiên một mẫu mỗi cụm trước khi lấy thêm cùng cụm.
            seen, first, extra = set(), [], []
            for r in pool:
                (extra if r["group_id"] in seen else first).append(r)
                seen.add(r["group_id"])
            if len(pool) < n:
                raise ValueError(f"Thiếu mẫu {code}")
            block.extend((first + extra)[:n])
        selected.extend(block)
        cross.extend(rng.sample(block, 50))
        strata.update({r["id"]: name for r in block})
    if len(strata) != 600:
        raise ValueError("Thiếu hoặc trùng ID")
    rng.shuffle(selected)
    rng.shuffle(cross)
    return selected, cross, strata


def write_csv(path, columns, records):
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(records)


def prepare(out, selected, cross, strata):
    out.mkdir(parents=True, exist_ok=False)
    for name, key, rows in [(R1, "r1_label", selected), (R2, "r2_label", cross)]:
        write_csv(out / name, ["id", "raw", key, "ghi_chu"], ((r["id"], r["raw"], "", "") for r in rows))
    manifest = {"seed": SEED, "test_sha256": SHA256, "strata": strata, "quotas": QUOTAS,
                "cross": [r["id"] for r in cross], "status": "pending_annotation"}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def labels(path, column, expected, *, allow_blank=False):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        columns = reader.fieldnames or []
        if not {"id", "raw", column}.issubset(columns) or len(columns) != len(set(columns)):
            raise ValueError(f"{path.name} thiếu hoặc trùng cột")
        rows = list(reader)
    if any(None in r or None in r.values() for r in rows):
        raise ValueError(f"{path.name} sai số cột")
    by_id = {r["id"]: r for r in rows}
    if len(rows) != len(by_id) or set(by_id) != {r["id"] for r in expected}:
        raise ValueError(f"{path.name} sai bộ ID hoặc trùng ID")
    for original in expected:
        r = by_id[original["id"]]
        if r["raw"].replace("\r\n", "\n") != original["raw"].replace("\r\n", "\n"):
            raise ValueError(f"{path.name} sai nội dung ở {r['id']}")
        if allow_blank and not r[column]:
            continue
        if r[column] not in ("0", "1"):
            raise ValueError(f"{path.name} còn nhãn trống hoặc ngoài 0/1 ở {r['id']}")
    return {i: int(r[column]) for i, r in by_id.items() if r[column]}


def score(out, selected, cross):
    a = labels(out / R1, "r1_label", selected)
    b = labels(out / R2, "r2_label", cross)
    n = len(b)
    counts_a = Counter(a[i] for i in b)
    counts_b = Counter(b.values())
    expected = sum(counts_a[k] * counts_b[k] for k in (0, 1))
    if expected == n * n:
        raise ValueError("Không xác định được kappa vì chỉ có một lớp chung")
    matches = sum(a[i] == b[i] for i in b)
    kappa = (matches * n - expected) / (n * n - expected)
    print(f"Đồng ý {matches}/{n}, Cohen's kappa = {kappa:.6f}")
    if matches < n:
        print("ID bất đồng:", ", ".join(sorted(i for i in b if a[i] != b[i])))
    if kappa < 0.8:
        raise ValueError("Kappa dưới 0,8. Rà bất đồng và gán lại độc lập.")
    write_csv(out / "gold.csv", ["id", "label"], sorted(a.items()))
    return kappa


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "check", "score"])
    parser.add_argument("--out", type=Path, default=Path("data/gold/issue-7"))
    args = parser.parse_args()
    try:
        selected, cross, strata = sample()
        if args.action == "prepare":
            prepare(args.out, selected, cross, strata)
        elif args.action == "check":
            for name, col, rows in [(R1, "r1_label", selected), (R2, "r2_label", cross)]:
                done = labels(args.out / name, col, rows, allow_blank=True)
                print(f"{name}: {len(done)}/{len(rows)}")
        else:
            score(args.out, selected, cross)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
