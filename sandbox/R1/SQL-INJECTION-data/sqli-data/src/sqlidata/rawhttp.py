"""Dựng và tách request HTTP thô.

parse_raw CHỈ để điền các trường của schema (R1). Parser phục vụ chấm điểm và
giải mã đa lớp là việc của R3/R2. Quy ước quan trọng: query/body/cookie được lưu
NGUYÊN VĂN (chưa url-decode) để chuỗi giải mã phía sau tự xử lý.
"""
from __future__ import annotations

import re
from urllib.parse import quote

CRLF = "\r\n"


def normalize_newlines(raw: str) -> str:
    """Đưa mọi kiểu xuống dòng về \\r\\n (form nhập tay và file nguồn hay lệch)."""
    return raw.replace("\r\n", "\n").replace("\r", "\n").replace("\n", CRLF)


def build_raw(method: str, path: str, query: list, headers: list, body: str = "") -> str:
    """query: [[tên, giá trị đã mã hóa]], headers: [(tên, giá trị)] theo thứ tự gửi."""
    target = path
    if query:
        target += "?" + "&".join(f"{k}={v}" if v is not None else k for k, v in query)
    lines = [f"{method} {target} HTTP/1.1"]
    hdrs = [(k, v) for k, v in headers if k.lower() != "content-length"]
    if body or any(k.lower() == "content-length" for k, _ in headers):
        hdrs.append(("Content-Length", str(len(body.encode("utf-8")))))
    lines += [f"{k}: {v}" for k, v in hdrs]
    return CRLF.join(lines) + CRLF + CRLF + body


def assemble_raw(request_line: str, headers: list, body: str = "") -> str:
    """Ghép request thô từ dòng đầu + header giữ nguyên (không tự thêm Content-Length)."""
    return CRLF.join([request_line] + [f"{k}: {v}" for k, v in headers]) + CRLF + CRLF + body


def enc(value: str) -> str:
    """Mã hóa phần trăm một giá trị, dùng chung cho cả mẫu lành tính lẫn tấn công."""
    return quote(value, safe="")


def parse_raw(raw: str) -> dict:
    if not isinstance(raw, str):
        raise TypeError("raw must be str; decode transport bytes explicitly")
    boundary = re.search(r"\r\n\r\n|\n\n|\r\r", raw)
    if boundary is None:
        raise ValueError("HTTP header/body separator is missing")
    head, body = raw[:boundary.start()], raw[boundary.end():]
    lines = re.split(r"\r\n|\n|\r", head)
    method, _, rest = lines[0].partition(" ")
    target = rest.rsplit(" HTTP/", 1)[0] if " HTTP/" in rest else rest  # target có thể chứa khoảng trắng
    path, _, qs = target.partition("?")
    query = []
    if qs:
        for part in qs.split("&"):
            if part == "":
                continue
            k, eq, v = part.partition("=")
            query.append([k, v if eq else ""])
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, _, v = line.partition(":")
            headers[k.strip().lower()] = v.strip()
    cookies = {}
    for part in headers.get("cookie", "").split(";"):
        if "=" in part:
            k, _, v = part.strip().partition("=")
            cookies[k] = v
    return {
        "method": method.upper(),
        "path": path or "/",
        "query": query,
        "headers": headers,
        "cookies": cookies,
        "body": body,
        "content_type": headers.get("content-type", "").split(";")[0].strip().lower(),
        "raw": raw,
    }


def compose_raw(method: str, target: str, headers: list, body: str = "") -> str:
    """Dựng request từ request-target NGUYÊN VĂN (không tách/ghép lại query -> không đổi byte nào).
    Bỏ Content-Length gốc, tính lại theo body."""
    hdrs = [(k, v) for k, v in headers if k.lower() != "content-length"]
    if body or any(k.lower() == "content-length" for k, _ in headers):
        hdrs.append(("Content-Length", str(len(body.encode("utf-8", "surrogatepass")))))
    lines = [f"{method} {target} HTTP/1.1"] + [f"{k}: {v}" for k, v in hdrs]
    return CRLF.join(lines) + CRLF + CRLF + body


def clean_target(target: str) -> str | None:
    """Đưa request-target về dạng origin-form '/path?query'. None nếu không dùng được."""
    import re
    t = target.strip().replace("\r", "%0D").replace("\n", "%0A").replace(" ", "%20")
    t = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.-]*://[^/?#]*", "", t)  # bỏ scheme://host của URL tuyệt đối
    if t.startswith("?"):
        t = "/" + t
    return t if t.startswith("/") else None
