"""HttpParamsDataset -> Sample.

Nguồn này CHỈ có giá trị tham số, không có request. Muốn dùng phải cấy vào khuôn request.
Nguyên tắc chống rò rỉ: mọi lựa chọn khuôn (method, path, tên tham số, User-Agent, vị trí
đặt giá trị) được bốc ngẫu nhiên từ hash của chính giá trị, ĐỘC LẬP với nhãn. Nhờ vậy
mô hình không thể đoán nhãn từ phần khuôn. Kiểm chứng bằng audit.py (meta-only AUC ~0.5).

Cảnh báo nguồn: benign lấy từ giá trị form của CSIC 2010 (địa chỉ, tên Tây Ban Nha);
SQLi sinh bằng sqlmap. Hai lớp khác nhau cả về phân phối ký tự lẫn ngôn ngữ -> dễ học
tương quan giả. Phải trộn với benign từ nguồn khác (lab tiếng Việt, SR-BH).
"""
from __future__ import annotations

import csv
import hashlib
import json
import random

from ..rawhttp import build_raw, enc, parse_raw
from ..schema import BENIGN, OTHER_ATTACK, SQLI, Sample

PATHS = ["/search", "/product", "/user/profile", "/items", "/login", "/api/v1/query",
         "/category", "/order", "/news", "/account/settings"]
PARAM_NAMES = ["q", "id", "name", "search", "user", "email", "city", "keyword", "item", "ref"]
EXTRA_PARAMS = [("page", "1"), ("lang", "en"), ("sort", "asc"), ("limit", "20"), ("v", "2")]
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/124.0 Mobile Safari/537.36",
]
ATTACK_MAP = {"norm": BENIGN, "sqli": SQLI}  # xss, cmdi, path-traversal -> OTHER_ATTACK


def _rng(payload: str) -> random.Random:
    # Tất định: cùng giá trị luôn ra cùng khuôn, không phụ thuộc thứ tự đọc file.
    return random.Random(int(hashlib.sha1(payload.encode("utf-8", "surrogatepass")).hexdigest()[:12], 16))


def embed(payload: str) -> str:
    r = _rng(payload)
    path = r.choice(PATHS)
    name = r.choice(PARAM_NAMES)
    ua = r.choice(USER_AGENTS)
    where = r.choice(["query", "query", "form", "json", "cookie"])
    extra = [p for p in EXTRA_PARAMS if r.random() < 0.3]
    headers = [("Host", "lab.local"), ("User-Agent", ua), ("Accept", "*/*")]
    v = enc(payload)

    if where == "query":
        q = [[name, v]] + [[k, enc(x)] for k, x in extra]
        r.shuffle(q)
        return build_raw("GET", path, q, headers)
    if where == "form":
        body = "&".join(f"{k}={x}" for k, x in [[name, v]] + [[k, enc(x)] for k, x in extra])
        h = headers + [("Content-Type", "application/x-www-form-urlencoded")]
        return build_raw("POST", path, [], h, body)
    if where == "json":
        obj = {name: payload, **{k: x for k, x in extra}}
        h = headers + [("Content-Type", "application/json")]
        return build_raw("POST", path, [], h, json.dumps(obj, ensure_ascii=False))
    # cookie
    return build_raw("GET", path, [[k, enc(x)] for k, x in extra], headers + [("Cookie", f"{name}={v}")])


def load(csv_path: str) -> list[Sample]:
    out = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            payload = row["payload"]
            label = ATTACK_MAP.get(row["attack_type"], OTHER_ATTACK)
            fields = parse_raw(embed(payload))
            s = Sample(source="httpparams", label=label, attack_family=row["attack_type"], **fields)
            s.validate()
            out.append(s)
    return out
