"""Tách mẫu SR-BH nghi sai nhãn sau khi chia tập, không đổi nhãn nguồn."""
import re
from urllib.parse import unquote_plus

from .schema import BENIGN, Sample

GIONG_SQLI = "giong_sqli"
TAN_CONG_KHAC = "tan_cong_khac"

_SQL = re.compile(
    r"\bsleep\s*\(\s*\d+\s*\)|\bwaitfor\s+delay\b|\bbenchmark\s*\("
    r"|\bunion\s+(?:all\s+)?select\b"
    r"""|['"]\s*(?:(?:order|group)\s+by\s+\d+\b|select\b)"""
)
# Cho phép chèn tên biến như $jj giữa các ký tự của đường dẫn.
_PASSWD = re.compile(r"(?:\$[a-z_]\w{0,31}?)?".join("etc/passwd"))
_KHAC = re.compile(
    r"win\.ini\b|\(\s*\)\s*\{\s*:|<script|\bonerror\s*=|jndi:|owasp\.org|<!--#exec"
    r"|[;|&`]\s*(?:cat|ping|get-help|start-sleep|(?:sleep|timeout)\s+\d+)\b(?!=)"
)


def giai_ma(text: str) -> str:
    return unquote_plus(unquote_plus(text))


def nhom_nghi_sai_nhan(sample: Sample) -> str | None:
    """Nếu khớp cả hai nhóm, ưu tiên nhóm giống SQLi để đếm đúng một lần."""
    if sample.source != "srbh2020" or sample.label != BENIGN:
        return None
    query = "&".join(f"{k}={v}" for k, v in sample.query)
    group = None
    for field in (sample.path, query, sample.body, *sample.cookies.values()):
        text = giai_ma(field).lower()
        if _SQL.search(text):
            return GIONG_SQLI
        if _KHAC.search(text) or _PASSWD.search(text):
            group = TAN_CONG_KHAC
    return group


def loc_srbh(samples: list[Sample]):
    """Giữ nguyên thứ tự, split và group_id do bước chia tập cấp."""
    kept, removed = [], []
    counts = {sp: {GIONG_SQLI: 0, TAN_CONG_KHAC: 0} for sp in ("train", "val", "test")}
    for sample in samples:
        group = nhom_nghi_sai_nhan(sample)
        if group is not None:
            counts[sample.split][group] += 1
        if group == GIONG_SQLI:
            removed.append(sample)
        else:
            kept.append(sample)
    return kept, removed, counts
