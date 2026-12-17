"""Lấy mẫu có seed để khống chế kích thước (MinHash trên cả triệu request sẽ rất chậm)."""
from __future__ import annotations

import random
from collections import defaultdict

from .schema import Sample


def cap_labels(samples: list[Sample], caps: dict[int, int | None], seed: int = 42):
    """caps: {label: số mẫu tối đa hoặc None}. Tất định theo (seed, id). Trả về (mẫu, báo cáo)."""
    by = defaultdict(list)
    for s in sorted(samples, key=lambda s: s.id):
        by[s.label].append(s)
    out, rep = [], {}
    for label, items in by.items():
        cap = caps.get(label)
        if cap is not None and len(items) > cap:
            items = random.Random(f"{seed}:{label}").sample(items, cap)
        rep[str(label)] = {"before": len(by[label]), "after": len(items)}
        out.extend(items)
    return out, rep
