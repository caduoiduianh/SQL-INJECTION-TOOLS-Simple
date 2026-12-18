"""Chuẩn hóa các trường mang dấu vân tay nguồn trước khi chia tập.

Vì sao: SR-BH có Host là hostname lạ và UA kiểu "Nmap Scripting Engine" chỉ xuất hiện ở lớp tấn công;
CSIC có UA Konqueror + JSESSIONID cố định. Nếu giữ nguyên, mô hình học dấu vân tay chứ không học SQLi.

Làm gì: giữ request-target, body, Content-Type, tên cookie nguyên văn (đây là vùng người dùng kiểm soát).
Đặt lại Host cố định, User-Agent bốc từ pool theo hash của id (độc lập với nhãn), bỏ các header phụ
(Accept-*, Referer, Origin, Pragma, Connection...). Giá trị cookie kiểu phiên/token -> "x".
Dữ liệu gốc vẫn còn ở data/raw/; chạy build với --no-scrub nếu cần bản không chuẩn hóa.
"""
from __future__ import annotations

import random
import re

from .adapters.httpparams import USER_AGENTS
from .rawhttp import compose_raw, parse_raw
from .schema import Sample

_SESSION_NAME = re.compile(r"(sess|sid|token|jsession|phpsess|auth|csrf|nonce)", re.I)


def scrub(s: Sample) -> Sample:
    rng = random.Random(int(s.id[:12], 16))
    headers = [("Host", "lab.local"), ("User-Agent", rng.choice(USER_AGENTS)), ("Accept", "*/*")]
    ctype_hdr = s.headers.get("content-type", "")
    if ctype_hdr:
        headers.append(("Content-Type", ctype_hdr))
    if s.cookies:
        headers.append(("Cookie", "; ".join(f"{k}={'x' if _SESSION_NAME.search(k) else v}" for k, v in s.cookies.items())))
    _, target, _ = s.raw.splitlines()[0].split(" ", 2)  # request-target gốc, không ghép lại
    fields = parse_raw(compose_raw(s.method, target, headers, s.body))
    return Sample(source=s.source, label=s.label, label_tier=s.label_tier,
                  attack_family=s.attack_family, timestamp=s.timestamp, **fields)
