"""Giải thích kết quả cho giao diện: danh sách dấu hiệu và tô sáng đoạn đáng ngờ.

Lưu ý (MVP): phần tô sáng dựa trên mẫu SQL quen thuộc (patterns.py), không phải
giải thích sâu từng quyết định của XGBoost.
"""
from __future__ import annotations

import html
import re

import numpy as np

from . import patterns as P
from .features import FEATURE_NAMES, handcrafted
from .preprocess import prepare

_HI = [P.TAUTOLOGY_RE, P.UNION_SELECT_RE, P.TIME_RE, P.STACKED_RE, P.INFO_SCHEMA_RE,
       P.COMMENT_RE, P.HEX_RE, P.INLINE_COMMENT_RE]
_LO = [re.compile(r"['\"]"), P.STRONG_KW_RE]
# union/**/select có comment ở giữa
_UNION_OBF = re.compile(r"union(?:\s|/\*.*?\*/)+(?:all(?:\s|/\*.*?\*/)+)?select", re.I | re.S)


def signals(raw: str) -> list[dict]:
    """Các dấu hiệu khác 0 của request (đặc trưng nhóm A), để hiện trên giao diện."""
    vals = dict(zip(FEATURE_NAMES, handcrafted(raw)))
    labels = {
        "quote_count": "Dấu nháy ' \"", "strong_kw": "Từ khóa SQL mạnh",
        "weak_kw": "Từ khóa SQL thông thường", "tautology": "Mẫu điều kiện luôn đúng (or 1=1)",
        "union_select": "union select", "time_based": "Truy vấn trì hoãn thời gian",
        "stacked": "Câu lệnh nối tiếp sau dấu ;", "info_schema": "Truy cập bảng hệ thống",
        "quote_comment": "Dấu nháy rồi tới comment SQL", "comment": "Ký tự comment SQL (-- /* #)",
        "obf_comment": "Chèn comment vào giữa từ khóa", "hex": "Chuỗi hex dài",
        "layers": "Số lớp mã hóa URL (từ 2 lớp là đáng ngờ)",
    }
    out = []
    for k, label in labels.items():
        v = vals[k]
        if k == "layers" and v < 2:
            continue
        if v:
            out.append({"signal": label, "value": int(v)})
    return out


def highlight_html(raw: str) -> tuple[str, int]:
    """Trả về (HTML có <mark>, số lớp mã hóa). Đã escape, an toàn để chèn vào trang."""
    p = prepare(raw)
    s = p.decoded
    lv = np.zeros(len(s), dtype=np.uint8)

    def paint(rx, level):
        for m in rx.finditer(s):
            if m.end() > m.start():
                lv[m.start():m.end()] = np.maximum(lv[m.start():m.end()], level)

    for rx in _HI + [_UNION_OBF]:
        paint(rx, 2)
    for rx in _LO:
        paint(rx, 1)
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and lv[j] == lv[i]:
            j += 1
        part = html.escape(s[i:j])
        if lv[i] == 2:
            out.append(
                f'<mark style="background:#FFC9C3;color:#1A1A1A;'
                f'font-weight:700;border-radius:4px;">{part}</mark>'
            )
        elif lv[i] == 1:
            out.append(
                f'<mark style="background:#FFEBB5;color:#1A1A1A;'
                f'font-weight:600;border-radius:4px;">{part}</mark>'
            )
        else:
            out.append(part)
        i = j
    return "".join(out), p.layers
