"""Khử trùng lặp chính xác + gần đúng (MinHash) và gom cụm.

Hai việc khác nhau, hai ngưỡng khác nhau:
  1. LOẠI mẫu: trùng chính xác, hoặc gần trùng (Jaccard >= near_thr, mặc định 0.9).
  2. GOM CỤM các mẫu còn lại: cùng "xương" (skeleton) hoặc Jaccard >= cluster_thr (0.7).
     group_id dùng để chia tập: không cụm nào được nằm ở hai tập khác nhau.
     Lý do: sqlmap sinh hàng nghìn payload chỉ khác số ngẫu nhiên; nếu tách chúng sang
     train và test thì test chỉ đo khả năng "nhớ", không phải khả năng tổng quát hóa.

Nếu cùng nội dung mà khác nhãn -> xung đột nhãn: loại cả nhóm và báo cáo (không chọn bừa).
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from urllib.parse import unquote_plus

from datasketch import MinHash, MinHashLSH

from .schema import SESSION_COOKIE, Sample

NUM_PERM = 128
SHINGLE = 5
MIN_LEN_NEAR = 8  # giá trị quá ngắn chỉ dedup chính xác, tránh "1902" ~ "1903"

_DIGITS = re.compile(r"\d+")
_HEX = re.compile(r"0x[0-9a-f]+")
_RAND4 = re.compile(r"(?<=['\"])[a-z]{4}(?=['\"]|$)")  # chuỗi ngẫu nhiên 4 chữ cái của sqlmap (có thể cụt ở cuối)


def norm_text(s: Sample) -> str:
    return " ".join(unquote_plus(v) for v in s.dedup_values()).lower().strip()


def skeleton(text: str) -> str:
    text = _HEX.sub("0x0", text)
    text = _RAND4.sub("s", text)
    return _DIGITS.sub("0", text)


def content_key(s: Sample) -> str:
    # Bỏ qua header (User-Agent...) vì khuôn do ta cấy; chỉ nội dung người dùng kiểm soát.
    blob = "\x1f".join([s.method, s.path, repr(s.query), s.body, s.content_type, repr(sorted((k, v) for k, v in s.cookies.items() if not SESSION_COOKIE.match(k)))])
    return hashlib.sha1(blob.encode("utf-8", "surrogatepass")).hexdigest()


def _minhash(text: str) -> MinHash:
    m = MinHash(num_perm=NUM_PERM)
    if len(text) < SHINGLE:
        m.update(text.encode("utf-8", "ignore"))
    for i in range(max(len(text) - SHINGLE + 1, 0)):
        m.update(text[i:i + SHINGLE].encode("utf-8", "ignore"))
    return m


class _UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def _components(uf: _UF, n: int) -> dict[int, list[int]]:
    comps = defaultdict(list)
    for i in range(n):
        comps[uf.find(i)].append(i)
    return comps


def _conflict_detail(samples: list[Sample], idxs: list[int]) -> dict:
    by_source = defaultdict(lambda: defaultdict(int))
    families_by_source_label = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for i in idxs:
        sample = samples[i]
        by_source[sample.source][sample.label] += 1
        families_by_source_label[sample.source][sample.label][sample.attack_family or "unknown"] += 1
    return {
        "ids": [samples[i].id for i in sorted(idxs, key=lambda i: samples[i].id)],
        "source_label_counts": {
            source: {str(label): count for label, count in sorted(labels.items())}
            for source, labels in sorted(by_source.items())
        },
        "source_label_attack_families": {
            source: {
                str(label): dict(sorted(families.items()))
                for label, families in sorted(labels.items())
            }
            for source, labels in sorted(families_by_source_label.items())
        },
    }


def _lsh_union(texts: list[str], thr: float, uf: _UF, eligible: list[int]) -> None:
    lsh = MinHashLSH(threshold=thr, num_perm=NUM_PERM)
    mhs = {}
    for i in eligible:
        mhs[i] = _minhash(texts[i])
        lsh.insert(str(i), mhs[i])
    for i in eligible:
        for j in lsh.query(mhs[i]):
            j = int(j)
            if j != i and mhs[i].jaccard(mhs[j]) >= thr:
                uf.union(i, j)


def dedup_and_cluster(samples: list[Sample], near_thr: float = 0.9, cluster_thr: float = 0.7):
    if any(s.label_tier == "gold" for s in samples):
        raise ValueError("gold must remain outside training dedup/build")
    samples = sorted(samples, key=lambda s: s.id)  # tất định
    report = {"input": len(samples), "by_source_in": dict(Counter(s.source for s in samples))}

    # 1) trùng chính xác theo nội dung
    by_key = defaultdict(list)
    for i, s in enumerate(samples):
        by_key[content_key(s)].append(i)
    keep, conflict = [], 0
    exact_conflict_groups = []
    exact_conflict_by_source = defaultdict(lambda: defaultdict(int))
    for idxs in by_key.values():
        if len({samples[i].label for i in idxs}) > 1:
            conflict += len(idxs)
            for i in idxs:
                exact_conflict_by_source[samples[i].source][samples[i].label] += 1
            if len(exact_conflict_groups) < 20:
                exact_conflict_groups.append(_conflict_detail(samples, idxs))
            continue
        keep.append(idxs[0])
    report["exact_removed"] = len(samples) - len(keep) - conflict
    report["label_conflict_removed"] = conflict
    report["label_conflict_groups"] = sum(
        len({samples[i].label for i in idxs}) > 1 for idxs in by_key.values())
    report["label_conflict_removed_by_source_label"] = {
        source: {str(label): count for label, count in sorted(labels.items())}
        for source, labels in sorted(exact_conflict_by_source.items())
    }
    report["label_conflict_examples"] = exact_conflict_groups
    cur = [samples[i] for i in sorted(keep)]

    # 2) gần trùng (Jaccard >= near_thr)
    texts = [norm_text(s) for s in cur]
    uf = _UF(len(cur))
    _lsh_union(texts, near_thr, uf, [i for i, t in enumerate(texts) if len(t) >= MIN_LEN_NEAR])
    kept2, near_removed, near_conflict = [], 0, 0
    near_conflict_groups = []
    near_conflict_group_count = 0
    near_conflict_by_source = defaultdict(lambda: defaultdict(int))
    for comp in _components(uf, len(cur)).values():
        if len({cur[i].label for i in comp}) > 1:
            near_conflict += len(comp)
            near_conflict_group_count += 1
            for i in comp:
                near_conflict_by_source[cur[i].source][cur[i].label] += 1
            if len(near_conflict_groups) < 20:
                near_conflict_groups.append(_conflict_detail(cur, comp))
            continue
        kept2.append(min(comp))
        near_removed += len(comp) - 1
    report["near_removed"] = near_removed
    report["near_label_conflict_removed"] = near_conflict
    report["near_label_conflict_groups"] = near_conflict_group_count
    report["near_label_conflict_removed_by_source_label"] = {
        source: {str(label): count for label, count in sorted(labels.items())}
        for source, labels in sorted(near_conflict_by_source.items())
    }
    report["near_label_conflict_examples"] = near_conflict_groups
    cur = [cur[i] for i in sorted(kept2)]

    # 3) gom cụm
    skels = [skeleton(norm_text(s)) for s in cur]
    # Khóa bằng nhau gồm cả path: request không tham số (text rỗng) KHÔNG được dồn hết vào một cụm.
    keys = [skeleton(s.path.lower()) + "|" + k for s, k in zip(cur, skels)]
    uf = _UF(len(cur))
    first_by_skel = {}
    for i, k in enumerate(keys):
        if k in first_by_skel:
            uf.union(first_by_skel[k], i)
        else:
            first_by_skel[k] = i
    _lsh_union(skels, cluster_thr, uf, [i for i, t in enumerate(skels) if len(t) >= MIN_LEN_NEAR])
    comps = _components(uf, len(cur))
    for comp in comps.values():
        gid = "g" + hashlib.sha1(cur[min(comp)].id.encode()).hexdigest()[:10]
        for i in comp:
            cur[i].group_id = gid
    sizes = sorted((len(c) for c in comps.values()), reverse=True)
    report.update({
        "output": len(cur),
        "removed_total": len(samples) - len(cur),
        "clusters": len(comps),
        "largest_clusters": sizes[:5],
        "largest_cluster_share": round((sizes[0] if sizes else 0) / max(len(cur), 1), 4),
        "by_source_out": dict(Counter(s.source for s in cur)),
        "by_label_out": dict(Counter(s.label for s in cur)),
        "near_thr": near_thr,
        "cluster_thr": cluster_thr,
    })
    return cur, report
