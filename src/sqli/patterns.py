"""Mẫu regex và danh sách từ khóa dùng chung cho toàn dự án.

Đây là nguồn duy nhất cho các dấu hiệu SQLi. Baseline, đặc trưng nhóm A,
bộ lọc nhãn và phần tô sáng trên giao diện đều dùng chung file này, nên
sửa ở đây là đủ.
"""
import re

# Từ khóa SQL mạnh (hiếm khi xuất hiện trong request bình thường)
STRONG_KW = [
    "select", "union", "insert", "update", "delete", "drop", "sleep",
    "benchmark", "waitfor", "having", "concat", "load_file", "outfile", "exec",
]
# Từ khóa thông thường (xuất hiện cả trong văn bản bình thường)
WEAK_KW = ["or", "and", "from", "where", "null"]

# Mẫu điều kiện luôn đúng: or 1=1, or '1'='1', and 'a'='a' ...
TAUTOLOGY_RE = re.compile(
    r"\b(?:or|and)\b\s*\(?\s*(['\"]?)(\w+)\1\s*(?:=|like)\s*\(?\s*(['\"]?)\2\3?",
    re.I,
)
UNION_SELECT_RE = re.compile(r"\bunion\b(?:\s+all)?\s+select\b", re.I)
TIME_RE = re.compile(r"\b(?:sleep|benchmark|pg_sleep)\s*\(|waitfor\s+delay", re.I)
STACKED_RE = re.compile(
    r";\s*(?:select|insert|update|delete|drop|exec|create|alter|truncate)\b", re.I
)
INFO_SCHEMA_RE = re.compile(r"information_schema|sysobjects|pg_catalog|@@version", re.I)
# dấu nháy rồi tới comment SQL, ví dụ admin'--
QUOTE_COMMENT_RE = re.compile(r"['\"]\s*\)?\s*(?:--|#|/\*)")
# ký tự comment SQL: --  /*  # ở cuối dòng
COMMENT_RE = re.compile(r"--(?=[\s&]|$)|/\*|#\s*$", re.M)
# comment chèn vào giữa từ khóa, ví dụ un/**/ion
OBF_COMMENT_RE = re.compile(r"[a-z]/\*.*?\*/[a-z]", re.S)
HEX_RE = re.compile(r"0x[0-9a-f]{6,}", re.I)
INLINE_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)

# Cặp (tên hiển thị, regex) dùng cho danh sách dấu hiệu trên giao diện
SIGNALS = [
    ("Mẫu điều kiện luôn đúng (or 1=1)", TAUTOLOGY_RE),
    ("union select", UNION_SELECT_RE),
    ("Truy vấn trì hoãn thời gian", TIME_RE),
    ("Câu lệnh nối tiếp sau dấu ;", STACKED_RE),
    ("Truy cập bảng hệ thống", INFO_SCHEMA_RE),
    ("Dấu nháy rồi tới comment SQL", QUOTE_COMMENT_RE),
    ("Ký tự comment SQL (-- /* #)", COMMENT_RE),
    ("Chèn comment vào giữa từ khóa", OBF_COMMENT_RE),
    ("Chuỗi hex dài", HEX_RE),
]


def word_regex(words):
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b", re.I)


STRONG_KW_RE = word_regex(STRONG_KW)
WEAK_KW_RE = word_regex(WEAK_KW)
