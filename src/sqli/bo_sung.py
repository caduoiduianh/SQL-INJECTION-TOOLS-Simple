"""Bổ sung mẫu học bằng cách cấy lại giá trị SẴN CÓ TRONG TRAIN vào cookie, JSON và đường dẫn.

Vì sao: chỉ khoảng 3% mẫu SQLi trong train nằm ở cookie, nên mô hình yếu ở vị trí này.
Nguyên tắc:
- Chỉ dùng train. Validation, test, external và stress không bị đụng tới.
- Vị trí, khuôn và tiền tố được bốc giống nhau cho cả hai nhãn, để "nằm ở cookie" không thành dấu hiệu.
- Tất định theo seed.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from urllib.parse import quote, unquote_plus

import pandas as pd

from sqlidata.schema import read_jsonl

NGUON = {"httpparams", "sqli_aug", "hardneg"}
TEN_GIA_TRI = {"q", "id", "name", "search", "user", "email", "city", "keyword", "item", "ref"}
PATHS = ["/cart", "/profile", "/catalog", "/api/v2/items", "/api/v2/users", "/report", "/booking", "/notes"]
NAMES = ["sid", "pref", "code", "cart_id", "token", "note", "ref_no", "theme", "uid", "tag"]
KY_TU_MK = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@$%^&*()_=+;:',.?/"


def _gia_tri(s) -> str | None:
    """Lấy lại giá trị đã cấy trong request của các nguồn chỉ có giá trị tham số."""
    for loc, name, v in s.ml_parameters():
        name = name.lstrip("/")
        if name in TEN_GIA_TRI:
            return v if loc == "json" else unquote_plus(v)
    return None


def _ma(r: random.Random) -> str:
    chu = "".join(r.choice("ABCDEGHKLMNPQRSTVX") for _ in range(r.randint(1, 4)))
    return r.choice([f"{chu}{r.randint(1, 99999)}", f"{chu}-{r.randint(2020, 2027)}-{r.randint(1, 99):02d}",
                     str(r.randint(1, 99999999)), f"{chu.lower()}{r.randint(1, 99)}"])


def _cay(v: str, r: random.Random) -> str:
    path, name = r.choice(PATHS), r.choice(NAMES)
    vi_tri = r.choices(["cookie", "json", "path", "form"], [5, 3, 1, 1])[0]
    ma_hoa = quote(v, safe="") if r.random() < 0.7 else None
    if vi_tri == "cookie":
        gt = ma_hoa or v.replace(";", "%3B").replace("\n", " ").replace("\r", " ")
        cookies = [f"{name}={gt}"] + ([f"lang={r.choice(['vi', 'en'])}"] if r.random() < 0.6 else [])
        r.shuffle(cookies)
        return f"GET {path} HTTP/1.1\nHost: lab.local\nCookie: {'; '.join(cookies)}\n\n"
    if vi_tri == "json":
        body = json.dumps({name: v, **({"source": "web"} if r.random() < 0.5 else {})}, ensure_ascii=False)
        return f"POST {path} HTTP/1.1\nHost: lab.local\nContent-Type: application/json\n\n{body}"
    if vi_tri == "path":
        return f"GET {path}/{quote(v, safe='')} HTTP/1.1\nHost: lab.local\n\n"
    return (f"POST {path} HTTP/1.1\nHost: lab.local\nContent-Type: application/x-www-form-urlencoded\n\n"
            f"{name}={quote(v, safe='')}&page=1")


def _mat_khau(r: random.Random) -> str:
    """Mật khẩu ngẫu nhiên. Bỏ chuỗi có dấu nháy đi liền dấu đóng câu: theo quy tắc gán nhãn đó là ca mơ hồ."""
    while True:
        v = "".join(r.choice(KY_TU_MK) for _ in range(r.randint(8, 18)))
        if not any(x in v for x in ("';", "')", "'=", "'/*")):
            return v


def tao_bo_sung(train_jsonl: str | Path, n_moi_nhan: int = 6000, seed: int = 42) -> pd.DataFrame:
    """DataFrame (request, label, source) gồm n_moi_nhan mẫu mỗi nhãn, chỉ lấy giá trị từ train."""
    kho = {0: set(), 1: set()}
    for s in read_jsonl(str(train_jsonl)):
        if s.source in NGUON and (v := _gia_tri(s)):
            kho[s.label].add(v)
    trung = kho[0] & kho[1]
    r = random.Random(seed)
    rows, seen = [], set()
    for label in (0, 1):
        ds = sorted(kho[label] - trung)
        dem = 0
        for _ in range(n_moi_nhan * 5):
            if dem == n_moi_nhan:
                break
            v = _mat_khau(r) if label == 0 and r.random() < 0.15 else r.choice(ds)
            if r.random() < 0.4:
                v = _ma(r) + r.choice(["", "", " "]) + v  # dạng dính liền: BK01and 1=1; nhãn 0 cũng có: BK01áo khoác
            req = _cay(v, r)
            if req not in seen:
                seen.add(req)
                rows.append((req, label, "bo_sung"))
                dem += 1
    return pd.DataFrame(rows, columns=["request", "label", "source"])
