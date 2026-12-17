"""Heuristic tách SQLi khỏi tấn công khác, CHỈ dùng cho CSIC 2010 (file anomalous không có nhãn loại).

CẢNH BÁO VÒNG TRÒN: đây là luật regex. Nếu dùng nhãn này để đo "ML hơn luật bao nhiêu" (RQ1)
thì luật có lợi thế sân nhà. Vì vậy mẫu gán bằng hàm này mang label_tier = "heuristic";
R4 nên loại chúng khỏi tập chấm RQ1 hoặc chỉ dùng sau khi đã kiểm tay một mẫu đại diện.
"""
from __future__ import annotations

import re
from urllib.parse import unquote_plus

PATTERNS = {
    "union_select": r"\bunion\b[\s\S]{0,60}\bselect\b",
    "select_from": r"\bselect\b[\s\S]{0,80}\bfrom\b",
    "ddl_dml": r"\b(drop|alter|truncate)\s+(table|database)\b|\binsert\s+into\b|\bdelete\s+from\b|\bupdate\s+\w+\s+set\b",
    # Đóng chuỗi rồi or/and: có dấu cách (' or 1) hoặc dính liền dấu nháy ('or'a'='a, CSIC có ~117 mẫu dạng này).
    "quote_logic": r"['\"]\s*(or|and)\s+['\"\d(]|['\"]\s*(or|and)['\"(]",
    # Cú dò của máy quét Paros: chèn dấu nháy + 'INJECTED_PARAM để xem câu SQL có vỡ không.
    # Đã chốt 17/12/2026: tính là SQLi (ca "payload dò tìm" trong docs/du-lieu/quy_tac_gan_nhan.md).
    # Nhận ra qua attack_family chứa "probe" để báo cáo tách riêng.
    "probe": r"'injected_param",
    "tautology": r"\b(or|and)\b\s+['\"]?\w+['\"]?\s*(=|like)\s*['\"]?\w+",
    "comment": r"--\s*$|--\s|;\s*--|/\*[\s\S]*?\*/",
    "stacked": r"['\"]\s*;\s*(select|drop|insert|update|delete|exec|shutdown|waitfor)\b",
    "time_func": r"\b(waitfor\s+delay|sleep\s*\(|benchmark\s*\(|pg_sleep\s*\()",
    "meta": r"\b(information_schema|xp_cmdshell|sysobjects|load_file\s*\(|into\s+outfile)\b",
}
_COMPILED = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}


def decode_text(path: str, values: list[str]) -> str:
    text = " ".join([path] + values)
    for _ in range(2):  # chịu được mã hóa hai lớp
        text = unquote_plus(text, encoding="latin-1", errors="replace")
    return text.lower()


def sqli_hits(path: str, values: list[str]) -> list[str]:
    text = decode_text(path, values)
    return [name for name, rx in _COMPILED.items() if rx.search(text)]
