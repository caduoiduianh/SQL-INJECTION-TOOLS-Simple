"""Nhóm đặc trưng C: đổi request thành chuỗi "loại từ" rồi nối 2-3 loại liền nhau.

Ý tưởng: giữ nguyên từ khóa SQL và ký hiệu, còn số nào cũng thành N, chữ nào cũng thành W.
"BKHN01and 2996=5423" -> W N and N = N, giống "1 and 7=7", nên mô hình học cấu trúc
câu thay vì mặt chữ. Chữ và số dính liền cũng được tách ra ("01and" -> N and).
"""
from __future__ import annotations

import re

from .preprocess import prepare

KEYWORDS = frozenset("""
select union insert update delete drop sleep benchmark waitfor delay having concat exec or and not xor
from where null like rlike in is between order group by limit all as into values set table database cast
convert char chr ascii substring substr case when then else end if exists version user count top procedure
analyse declare begin
""".split())
TOKEN_RE = re.compile(
    r"/\*|\*/|--|\|\||&&|<=|>=|<>|!=|@@|0x[0-9a-f]+|\d+(?:\.\d+)?|[^\W\d_]+|_+|\n|[^\s\w]")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def _loai(w: str) -> str:
    if w == "\n":
        return "NL"  # ranh giới giữa đường dẫn, body và từng cookie
    if w in KEYWORDS:
        return w
    if w[0].isdigit():
        return "N"
    return "W" if w[0].isalpha() else w


def token_types(raw: str) -> list[str]:
    """Chuỗi loại từ của một request. Có comment chèn giữa từ khóa thì thêm bản đã nối liền."""
    p = prepare(raw)
    out = []
    for text in ([p.n1] if p.n1 == p.n2 else [p.n1, p.n2]):
        out += [_loai(w) for w in TOKEN_RE.findall(text.translate(QUOTES))]
        out.append("NL")
    return out
