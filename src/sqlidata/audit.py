"""Kiểm tra rò rỉ và tương quan giả trên dataset đã dựng.

    python -m sqlidata.audit --dir data/processed

Ba phép thử (đúng các "dấu hiệu đang có vấn đề" trong tài liệu tổng quan):
  1. Không cụm nào nằm ở hai tập.
  2. Meta-only: chỉ dùng phần khuôn (method, path, User-Agent, tên tham số, vị trí, độ dài...)
     mà phân loại được -> khuôn đang lộ nhãn. AUC phải ~0.5.
  3. Baseline TF-IDF char n-gram + LR trên giá trị tham số. >99.5% ngay lần đầu -> nghi rò rỉ.
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

from .schema import read_jsonl
from .split import check_no_group_leak


def meta_features(s):
    where = ("cookie" if s.cookies else "query" if s.query else
             "json" if s.content_type == "application/json" else "form")
    f = {"method": s.method, "path": s.path, "ua": s.headers.get("user-agent", ""),
         "ctype": s.content_type, "where": where, "host": s.headers.get("host", ""),
         "nparams": str(len(s.query) + (s.body.count("&") + 1 if s.body else 0)),
         "ua_len": str(len(s.headers.get("user-agent", "")))}
    for k, _ in s.query:
        f["qname=" + k] = 1
    return f


def text_of(s):
    return "\n".join(s.ml_values())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="data/processed")
    a = ap.parse_args(argv)
    sets = {n: read_jsonl(os.path.join(a.dir, f"{n}.jsonl")) for n in ("train", "val", "test")}
    check_no_group_leak(sum(sets.values(), []))
    print("[1] group leak: OK (không cụm nào nằm ở 2 tập)")

    ytr = np.array([s.label for s in sets["train"]])
    yte = np.array([s.label for s in sets["test"]])

    from collections import Counter, defaultdict
    tab = defaultdict(Counter)
    for s in sets["train"] + sets["val"] + sets["test"]:
        tab[s.source][s.label] += 1
    print("[0] nguồn x nhãn (train+val+test):")
    for src, c in sorted(tab.items()):
        n = sum(c.values())
        print(f"    {src:12s} n={n:7d}  benign={c[0]:7d}  sqli={c[1]:7d}  sqli_rate={c[1] / n:.3f}")
    rate = {src: tab[src][1] / sum(tab[src].values()) for src in tab}
    if len(tab) > 1:
        auc_src = roc_auc_score(yte, [rate[s.source] for s in sets["test"]])
        print(f"    source-only AUC (test) = {auc_src:.3f}  -> {'OK' if auc_src < 0.65 else 'NGUỒN ĐANG LỘ NHÃN (mỗi nguồn nghiêng hẳn về một lớp)'}")

    dv = DictVectorizer()
    Xtr = dv.fit_transform([meta_features(s) for s in sets["train"]])
    Xte = dv.transform([meta_features(s) for s in sets["test"]])
    m = LogisticRegression(max_iter=1000).fit(Xtr, ytr)
    auc_meta = roc_auc_score(yte, m.predict_proba(Xte)[:, 1])
    print(f"[2] meta-only AUC (test) = {auc_meta:.3f}  -> {'OK' if auc_meta < 0.6 else 'KHUÔN ĐANG LỘ NHÃN'}")

    tf = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
    Ttr = tf.fit_transform([text_of(s) for s in sets["train"]])
    Tte = tf.transform([text_of(s) for s in sets["test"]])
    lr = LogisticRegression(max_iter=2000, class_weight="balanced").fit(Ttr, ytr)
    p = lr.predict_proba(Tte)[:, 1]
    pred = (p >= 0.5).astype(int)
    tp = int(((pred == 1) & (yte == 1)).sum()); fp = int(((pred == 1) & (yte == 0)).sum())
    fn = int(((pred == 0) & (yte == 1)).sum())
    prec, rec = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    ap_ = average_precision_score(yte, p)
    print(f"[3] baseline TF-IDF+LR (test): P={prec:.4f} R={rec:.4f} F1={f1:.4f} PR-AUC={ap_:.4f}")
    if f1 > 0.995:
        print("    CẢNH BÁO: >99.5% ngay lần đầu -> nghi rò rỉ / nguồn quá dễ phân biệt")

    # top đặc trưng: có phải dấu vân tay nguồn?
    names = np.array(tf.get_feature_names_out())
    coef = lr.coef_[0]
    print("    top n-gram -> SQLi :", [repr(x) for x in names[np.argsort(-coef)[:12]]])
    print("    top n-gram -> benign:", [repr(x) for x in names[np.argsort(coef)[:12]]])
    json.dump({"meta_only_auc": auc_meta, "f1": f1, "pr_auc": ap_},
              open(os.path.join(a.dir, "audit.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
