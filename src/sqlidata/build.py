"""Một lệnh dựng lại dataset từ nguồn thô:

    python -m sqlidata.build \
        --httpparams data/raw/HttpParamsDataset/payload_full.csv \
        --csic-dir   data/raw/csic2010 \
        --srbh       data/raw/srbh2020/data_capec_multilabel.csv \
        --out data/processed

Thêm nguồn mới = viết adapter trả về list[Sample] rồi nối vào đây.
Trần số mẫu (--cap-*) áp dụng RIÊNG cho từng nguồn csic2010 và srbh2020 (httpparams không bị trần);
mọi trần được ghi vào manifest.json.
"""
from __future__ import annotations

import argparse
import json
import os

from .adapters import csic2010, hardneg, httpparams, sqli_aug, srbh2020
from .dedup import dedup_and_cluster
from .loc_srbh import GIONG_SQLI, loc_srbh
from .sampling import cap_labels
from .schema import BENIGN, OTHER_ATTACK, SQLI, write_jsonl
from .scrub import scrub
from .split import check_no_group_leak, split_samples, summarize


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--httpparams", help="đường dẫn payload_full.csv")
    ap.add_argument("--csic-dir", help="thư mục chứa các file .txt của CSIC 2010")
    ap.add_argument("--srbh", help="đường dẫn data_capec_multilabel.csv")
    ap.add_argument("--loc-srbh", action="store_true", help="chỉ tách mẫu SR-BH nhãn 0 giống SQLi sau khi chia tập")
    ap.add_argument("--hardneg", type=int, default=0,
                    help="số mẫu bình thường khó tự sinh (tên có dấu nháy, tiếng Việt, từ khóa SQL vô hại); 0 = không")
    ap.add_argument("--sqli-aug", type=int, default=0,
                    help="số mẫu SQLi dò tìm bổ sung (ORDER BY n, con số + dấu nháy); 0 = không")
    ap.add_argument("--out", default="data/processed")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--near-thr", type=float, default=0.9)
    ap.add_argument("--cluster-thr", type=float, default=0.7)
    ap.add_argument("--cap-benign", type=int, default=60000, help="trần benign mỗi nguồn (0 = không trần)")
    ap.add_argument("--cap-sqli", type=int, default=60000, help="trần SQLi mỗi nguồn (0 = không trần)")
    ap.add_argument("--cap-other", type=int, default=20000, help="trần tấn công khác mỗi nguồn (0 = không trần)")
    ap.add_argument("--no-scrub", action="store_true", help="giữ nguyên header gốc (không khuyến nghị cho huấn luyện)")
    a = ap.parse_args(argv)

    caps = {BENIGN: a.cap_benign or None, SQLI: a.cap_sqli or None, OTHER_ATTACK: a.cap_other or None}
    samples, loaders = [], {}
    if a.httpparams:
        s = httpparams.load(a.httpparams)
        samples += s
        loaders["httpparams"] = {"loaded": len(s)}
    if a.csic_dir:
        s, rep = csic2010.load(a.csic_dir)
        s, cap_rep = cap_labels(s, caps, a.seed)
        samples += s
        loaders["csic2010"] = {"loader": rep, "cap": cap_rep}
    if a.srbh:
        s, rep = srbh2020.load(a.srbh, caps, a.seed)
        samples += s
        loaders["srbh2020"] = {"loader": rep}
    if a.hardneg:
        s = hardneg.load(a.hardneg, a.seed)
        samples += s
        loaders["hardneg"] = {"loaded": len(s)}
    if a.sqli_aug:
        s = sqli_aug.load(a.sqli_aug, a.seed)
        samples += s
        loaders["sqli_aug"] = {"loaded": len(s)}
    assert samples, "chưa có nguồn nào"
    print(f"Đã nạp {len(samples)} mẫu từ {sorted(loaders)}")

    if not a.no_scrub:
        samples = [scrub(s) for s in samples]

    samples, dedup_report = dedup_and_cluster(samples, a.near_thr, a.cluster_thr)
    if dedup_report["largest_cluster_share"] > 0.05:
        print(f"CẢNH BÁO: cụm lớn nhất chiếm {dedup_report['largest_cluster_share']:.1%} dữ liệu -> chia tập sẽ lệch")
    main_set, other = split_samples(samples, a.seed)
    check_no_group_leak(main_set)

    os.makedirs(a.out, exist_ok=True)
    manifest = {"seed": a.seed, "scrubbed": not a.no_scrub, "caps": {str(k): v for k, v in caps.items()},
                "loaders": loaders, "files": {}, "dedup": dedup_report}
    if a.loc_srbh:
        main_set, removed, counts = loc_srbh(main_set)
        name = "srbh_nghi_sai_nhan.jsonl"
        manifest["files"][name] = write_jsonl(removed, os.path.join(a.out, name))
        manifest["loc_srbh"] = {"removed_group": GIONG_SQLI, "removed": len(removed), "by_split": counts}
    manifest["split"] = summarize(main_set)
    for name in ("train", "val", "test"):
        p = os.path.join(a.out, f"{name}.jsonl")
        manifest["files"][f"{name}.jsonl"] = write_jsonl([s for s in main_set if s.split == name], p)
    manifest["files"]["other_attack.jsonl"] = write_jsonl(other, os.path.join(a.out, "other_attack.jsonl"))

    with open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps({"loaders": loaders, "dedup": dedup_report, "split": manifest["split"]}, ensure_ascii=False, indent=2))
    print("SHA-256:")
    for k, v in manifest["files"].items():
        print(f"  {v}  {k}")


if __name__ == "__main__":
    main()
