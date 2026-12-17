"""Sinh dữ liệu GIẢ (synthetic) để chạy thử toàn bộ pipeline khi chưa có CSIC 2010.

Điểm số trên dữ liệu này vô nghĩa (quá dễ). Chỉ dùng để kiểm tra code chạy được.
Chạy:  python scripts/make_sample_data.py
"""
import random
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd  # noqa: E402

from sqli.data import dedupe, split  # noqa: E402

rng = random.Random(7)
WORDS = ["laptop", "ao thun", "giay the thao", "dien thoai", "tai nghe", "ban phim", "chuot",
         "sach hoc", "balo", "dong ho", "may anh", "tu lanh", "quat may", "den ban", "noi com"]
NAMES = ["nguyen.van.a", "tran.thi.b", "O'Brien", "D'Angelo", "le.minh", "pham.hoa", "an"]
COMMENTS = ["San pham tot, giao hang nhanh", "Please select size M or L", "Great price from this shop",
            "Mau dep, dung va vua", "union members welcome here", "Hang chinh hang, se mua lai",
            "Can tu van them ve bao hanh", "Delete my old address please"]

ATTACKS = [
    "1' OR '1'='1' --", "admin'--", "' OR 1=1#", "' OR 'a'='a", "1 OR 1=1",
    "1 UNION SELECT username,password FROM users--", "1 UNION ALL SELECT NULL,NULL,table_name FROM information_schema.tables--",
    "1; SELECT SLEEP(5)--", "1' AND SLEEP(5)#", "1; DROP TABLE users;--", "'; DROP TABLE orders;--",
    "1' UNION SELECT 1,@@version--", "1 AND benchmark(5000000,md5(1))--", "1;WAITFOR DELAY '0:0:5'--",
    "1 AND 0x61646d696e=0x61646d696e", "x' OR email LIKE '%admin%' --",
]


def obfuscate(p: str) -> str:
    r = rng.random()
    if r < 0.25:
        return p.replace("UNION", "UN/**/ION").replace("SELECT", "SEL/**/ECT")
    if r < 0.4:
        return "".join(c.upper() if rng.random() < 0.5 else c.lower() for c in p)
    return p


def normal_request() -> str:
    k = rng.random()
    if k < 0.35:
        return f"GET /search?q={quote(rng.choice(WORDS))}&page={rng.randint(1, 20)} HTTP/1.1\nHost: shop.example.com"
    if k < 0.55:
        return f"GET /product?id={rng.randint(1, 500)} HTTP/1.1\nHost: shop.example.com"
    if k < 0.7:
        return f"GET /category?name={quote(rng.choice(WORDS))} HTTP/1.1\nHost: shop.example.com"
    if k < 0.85:
        body = f"username={quote(rng.choice(NAMES))}&password=pw{rng.randint(100, 999)}"
        return f"POST /login HTTP/1.1\nHost: shop.example.com\nContent-Type: application/x-www-form-urlencoded\n\n{body}"
    body = f"comment={quote(rng.choice(COMMENTS))}&rating={rng.randint(1, 5)}"
    return f"POST /comment HTTP/1.1\nHost: shop.example.com\nContent-Type: application/x-www-form-urlencoded\n\n{body}"


def attack_request() -> str:
    payload = obfuscate(rng.choice(ATTACKS))
    enc = quote(payload, safe="/*")
    if rng.random() < 0.15:
        enc = quote(enc, safe="/*")  # mã hóa 2 lớp
    k = rng.random()
    if k < 0.45:
        return f"GET /product?id={enc}&ref={rng.randint(1, 9999)} HTTP/1.1\nHost: shop.example.com"
    if k < 0.75:
        return f"GET /search?q={enc}&page={rng.randint(1, 500)} HTTP/1.1\nHost: shop.example.com"
    body = f"username={enc}&password=pw{rng.randint(1, 9999)}"
    return f"POST /login HTTP/1.1\nHost: shop.example.com\nContent-Type: application/x-www-form-urlencoded\n\n{body}"


def main():
    rows = [(normal_request(), 0, "synthetic") for _ in range(1400)]
    rows += [(attack_request(), 1, "synthetic") for _ in range(700)]
    df = dedupe(pd.DataFrame(rows, columns=["request", "label", "source"]))
    tr, va, te = split(df)
    out = Path(__file__).resolve().parent.parent / "data" / "sample"
    out.mkdir(parents=True, exist_ok=True)
    for n, d in (("train", tr), ("val", va), ("test", te)):
        d.to_csv(out / f"{n}.csv", index=False)
        print(f"{n}: {len(d)} dòng, SQLi={int(d['label'].sum())}")


if __name__ == "__main__":
    main()
