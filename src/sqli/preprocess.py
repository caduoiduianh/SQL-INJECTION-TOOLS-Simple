"""Tiền xử lý HTTP request: tách phần cần phân tích, giải mã URL nhiều lớp, chuẩn hóa.

Phạm vi MVP: chỉ phân tích đường dẫn, tham số và body. Header (cookie, user-agent)
và tên miền KHÔNG được dùng, để mô hình không học theo "dấu vết" của cách tạo dữ liệu.
"""
from __future__ import annotations

import re
from typing import NamedTuple
from urllib.parse import unquote

from .patterns import INLINE_COMMENT_RE

METHODS = r"(?:GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS|TRACE|CONNECT)"
REQUEST_LINE_RE = re.compile(rf"^({METHODS})\s+(\S+)(?:\s+HTTP/[\d.]+)?\s*$", re.I)
# Dòng bắt đầu một request trong file log nhiều request
REQUEST_START_RE = re.compile(rf"^{METHODS}\s+\S+\s+HTTP/[\d.]+", re.I | re.M)
_ABS_URL_RE = re.compile(r"^[a-z][a-z0-9+.-]*://[^/?#]*", re.I)


class Prepared(NamedTuple):
    method: str
    target: str   # đường dẫn + tham số + body (chưa giải mã)
    decoded: str  # đã giải mã, giữ nguyên chữ hoa/thường
    low: str      # chữ thường
    n1: str       # chữ thường, comment /* */ thay bằng khoảng trắng
    n2: str       # chữ thường, comment /* */ bị xóa (nối liền: un/**/ion -> union)
    layers: int   # số lớp mã hóa URL đã giải


def extract_target(raw: str) -> tuple[str, str]:
    """Trả về (method, target). Target = đường dẫn + tham số + body.

    - Nếu dòng đầu là request line (GET /a?b=c HTTP/1.1) thì tách đúng phần.
    - Nếu không, coi cả chuỗi là payload / tham số.
    - Bỏ scheme và tên miền khỏi URL tuyệt đối (http://localhost:8080/x -> /x).
    """
    txt = raw.replace("\r\n", "\n").replace("\r", "\n").strip()
    first = txt.split("\n", 1)[0].strip() if txt else ""
    m = REQUEST_LINE_RE.match(first)
    if not m:
        return "", txt
    method, url = m.group(1).upper(), m.group(2)
    url = _ABS_URL_RE.sub("", url) or "/"
    parts = re.split(r"\n[ \t]*\n", txt, maxsplit=1)
    body = parts[1].strip() if len(parts) > 1 else ""
    return method, url + ("\n" + body if body else "")


def decode_layers(s: str, max_layers: int = 4) -> tuple[str, int]:
    """Giải mã URL nhiều lớp (%2527 -> %27 -> '). Trả về (chuỗi, số lớp)."""
    layers = 0
    s = s.replace("+", " ")
    while re.search(r"%[0-9a-fA-F]{2}", s) and layers < max_layers:
        d = unquote(s, encoding="utf-8", errors="replace")
        if d == s:
            break
        s, layers = d, layers + 1
    return s, layers


def prepare(raw: str) -> Prepared:
    method, target = extract_target(raw)
    decoded, layers = decode_layers(target)
    low = decoded.lower()
    n1 = INLINE_COMMENT_RE.sub(" ", low)
    n2 = INLINE_COMMENT_RE.sub("", low)
    return Prepared(method, target, decoded, low, n1, n2, layers)


def normalize_text(raw: str) -> str:
    """Chuỗi đưa vào TF-IDF (nhóm B). Có thể chỉnh cách chuẩn hóa tại đây."""
    p = prepare(raw)
    text = re.sub(r"\s+", " ", p.n1).strip()
    if p.n1 != p.n2:  # có comment chèn giữa từ khóa: thêm bản nối liền
        text += " " + re.sub(r"\s+", " ", p.n2).strip()
    return text


def split_requests(text: str) -> list[str]:
    """Tách file log thành từng request.

    - Nếu file có các dòng request line (GET ... HTTP/1.1): tách theo đó.
    - Nếu không: mỗi dòng không rỗng là một request / payload.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if REQUEST_START_RE.search(text):
        starts = [m.start() for m in REQUEST_START_RE.finditer(text)]
        parts = [text[a:b] for a, b in zip(starts, starts[1:] + [len(text)])]
    else:
        parts = text.split("\n")
    return [p.strip() for p in parts if p.strip()]
