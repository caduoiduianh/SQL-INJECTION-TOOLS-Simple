"""Bổ sung mẫu SQLi dạng DÒ TÌM còn thiếu trong dữ liệu nguồn -> Sample (nhãn SQLI).

Vì sao cần (17/12/2026): kiểm thử 100.000 mẫu cho thấy dò số cột `ORDER BY n` chỉ bắt được 62%,
và cú dò "con số + dấu nháy" (21010456') bị bỏ sót. CSIC, HttpParams, SR-BH có rất ít hai dạng này.

Hai nhóm (theo docs/du-lieu/quy_tac_gan_nhan.md, ca "payload dò tìm" -> SQLI):
- do_cot: <giá trị>[đóng chuỗi] ORDER BY n / GROUP BY n [comment]
- dau_nhay_sau_so: <con số>' hoặc <con số>" hoặc <con số>') ... (chỉ sau CON SỐ, để không lẫn với tên O'Brien)

Cấy vào request bằng httpparams.embed như hardneg -> khuôn độc lập nhãn.
attack_family = "aug:<nhóm>". label_tier = "auto" (sinh tự động, KHÔNG dùng làm tập chấm điểm chính).
Tất định theo seed.
"""
from __future__ import annotations

import random

from ..rawhttp import parse_raw
from ..schema import SQLI, Sample
from .httpparams import embed

BASES_NUM = ["1", "2", "5", "12", "42", "100", "2026", "21010456", "-1", "0", "999", "1337"]
BASES_WORD = ["abc", "test", "admin", "laptop", "ao-khoac", "sp01", "khach01", "vi", "asc", "name"]
CLOSERS = ["", "'", "\"", "')", "\")", ")"]
COMMENTS = ["", "--", "-- ", "-- -", "#", "/*", ";--", "%00"]
KEYWORDS = ["ORDER BY", "order by", "Order By", "GROUP BY", "group by", "ORDER/**/BY", "ORDER  BY"]


def _do_cot(r: random.Random) -> str:
    base = r.choice(BASES_NUM + BASES_WORD)
    close = r.choice(CLOSERS if not base.lstrip("-").isdigit() else CLOSERS)
    n = r.choice([r.randint(1, 12), r.randint(13, 60), r.choice([100, 999, 1337, 31337])])
    cols = str(n) if r.random() < 0.8 else ",".join(str(i) for i in range(1, r.randint(2, 6)))
    return f"{base}{close} {r.choice(KEYWORDS)} {cols}{r.choice(COMMENTS)}"


def _dau_nhay_sau_so(r: random.Random) -> str:
    base = r.choice(BASES_NUM)
    tail = r.choice(["'", "\"", "')", "\")", "''", "'\"", "`", "';", "'--", "\\'"])
    return f"{base}{tail}"


GROUPS = {"do_cot": _do_cot, "dau_nhay_sau_so": _dau_nhay_sau_so}


def generate_values(n: int, seed: int = 42) -> list[tuple[str, str]]:
    """Tối đa n cặp (nhóm, payload) không trùng; do_cot chiếm phần lớn vì đa dạng hơn."""
    r = random.Random(seed + 7)
    quota = {"do_cot": int(n * 0.85), "dau_nhay_sau_so": n - int(n * 0.85)}
    out = []
    for g, make in GROUPS.items():
        seen, misses = set(), 0
        while len(seen) < quota[g] and misses < 2000:
            v = make(r)
            if v in seen:
                misses += 1
                continue
            seen.add(v)
            out.append((g, v))
    return out


def load(n: int = 2000, seed: int = 42) -> list[Sample]:
    out = []
    for g, v in generate_values(n, seed):
        s = Sample(source="sqli_aug", label=SQLI, label_tier="auto", attack_family=f"aug:{g}", **parse_raw(embed(v)))
        s.validate()
        out.append(s)
    return out
