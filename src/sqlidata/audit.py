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


META_GROUPS = ("method", "path", "headers", "request_shape", "length")


def _body_field_count(s):
    if not s.body:
        return 0
    return s.body.count("&") + 1


LEGACY_META_FIELDS = ("method", "path", "ua", "ctype", "where", "host", "nparams", "ua_len", "qname")


def _legacy_meta_features(s, exclude=()):
    """Feature set used by the original audit, optionally excluding a field."""
    excluded = set(exclude)
    where = ("cookie" if s.cookies else "query" if s.query else
             "json" if s.content_type == "application/json" else "form")
    ua = s.headers.get("user-agent", "")
    values = {
        "method": s.method,
        "path": s.path,
        "ua": ua,
        "ctype": s.content_type,
        "where": where,
        "host": s.headers.get("host", ""),
        "nparams": str(len(s.query) + _body_field_count(s)),
        "ua_len": str(len(ua)),
    }
    f = {name: value for name, value in values.items() if name not in excluded}
    if "qname" not in excluded:
        for k, _ in s.query:
            f["qname=" + k] = 1
    return f


def meta_feature_groups(s):
    ua = s.headers.get("user-agent", "")
    try:
        parameters = s.ml_parameters()
    except (ValueError, TypeError):
        parameters = []
    locations = {"query": 0, "form": 0, "json": 0, "cookie": 0}
    names = {"query": set(), "form": set(), "json": set(), "cookie": set()}
    for location, name, _ in parameters:
        if location in locations:
            locations[location] += 1
            names[location].add(name)
    where = "+".join(location for location, count in locations.items() if count) or "none"
    groups = {
        "method": {"method": s.method},
        "path": {"path": s.path},
        "headers": {"ua": ua, "host": s.headers.get("host", ""),
                    "ctype": s.content_type, "ua_len": len(ua)},
        "request_shape": {"where": where, "query_count": locations["query"],
                          "form_field_count": locations["form"], "json_field_count": locations["json"],
                          "cookie_count": locations["cookie"], "nparams": len(parameters)},
        "length": {"path_len": len(s.path), "query_len": sum(len(k) + len(v) for k, v in s.query),
                   "body_len": len(s.body), "raw_len": len(s.raw)},
    }
    for location, location_names in names.items():
        for name in location_names:
            groups["request_shape"][f"{location}name={name}"] = 1
    return groups


def meta_features(s, group=None):
    groups = meta_feature_groups(s)
    if group == "legacy":
        return _legacy_meta_features(s)
    if group is not None:
        if group not in META_GROUPS:
            raise ValueError(f"unknown metadata feature group: {group}")
        return groups[group]
    return {key: value for fields in groups.values() for key, value in fields.items()}


def text_of(s):
    return "\n".join(s.ml_values())


def _auc(y_true, scores):
    return float(roc_auc_score(y_true, scores)) if len(set(y_true)) > 1 else None


def _fit_meta_model(x_train, y_train):
    return LogisticRegression(solver="newton-cg", max_iter=1000).fit(x_train, y_train)


def meta_only_diagnostics(train, test):
    """Return test AUC by metadata group and within each source.

    The source-only score uses rates estimated from train only, avoiding using
    test labels to construct the diagnostic baseline.
    """
    ytr = np.asarray([s.label for s in train])
    yte = np.asarray([s.label for s in test])
    groups = {"all": None, "legacy": "legacy", **{name: name for name in META_GROUPS}}
    aucs = {}
    all_probabilities = None
    probabilities_by_group = {}
    for name, group in groups.items():
        dv = DictVectorizer()
        xtr = dv.fit_transform([meta_features(s, group) for s in train])
        xte = dv.transform([meta_features(s, group) for s in test])
        model = _fit_meta_model(xtr, ytr)
        probabilities = model.predict_proba(xte)[:, 1]
        aucs[name] = _auc(yte, probabilities)
        probabilities_by_group[name] = probabilities
        if name == "all":
            all_probabilities = probabilities

    legacy_base_auc = aucs["legacy"]
    legacy_leave_one_out_auc = {}
    for field in LEGACY_META_FIELDS:
        dv = DictVectorizer()
        xtr = dv.fit_transform([_legacy_meta_features(s, (field,)) for s in train])
        xte = dv.transform([_legacy_meta_features(s, (field,)) for s in test])
        model = _fit_meta_model(xtr, ytr)
        legacy_leave_one_out_auc[field] = _auc(yte, model.predict_proba(xte)[:, 1])

    from collections import Counter
    train_counts = Counter(s.source for s in train)
    train_positive = Counter(s.source for s in train if s.label == 1)
    prior = float(np.mean(ytr))
    rates = {src: train_positive[src] / n for src, n in train_counts.items()}
    source_scores = [rates.get(s.source, prior) for s in test]
    by_source = {}
    by_source_group = {}
    for source in sorted({s.source for s in test}):
        idx = [i for i, s in enumerate(test) if s.source == source]
        by_source[source] = _auc(yte[idx], all_probabilities[idx])
        by_source_group[source] = {
            name: _auc(yte[idx], scores[idx])
            for name, scores in probabilities_by_group.items()
        }
    return {
        "meta_only_auc": aucs["all"],
        "meta_feature_auc": aucs,
        "meta_legacy_field_leave_one_out_auc": legacy_leave_one_out_auc,
        "meta_legacy_field_auc_change": {
            field: (None if auc is None or legacy_base_auc is None else round(auc - legacy_base_auc, 6))
            for field, auc in legacy_leave_one_out_auc.items()
        },
        "meta_only_auc_by_source": by_source,
        "meta_feature_auc_by_source": by_source_group,
        "source_only_auc": _auc(yte, source_scores),
        "source_sqli_rates_train": rates,
    }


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
    meta = meta_only_diagnostics(sets["train"], sets["test"])
    auc_meta = meta["meta_only_auc"]
    print(f"[2] meta-only AUC (test) = {auc_meta:.3f}  -> {'OK' if auc_meta < 0.6 else 'KHUÔN ĐANG LỘ NHÃN'}")
    print("    AUC theo nhóm metadata:", json.dumps(meta["meta_feature_auc"], ensure_ascii=False, sort_keys=True))
    print("    AUC khi bỏ từng trường metadata legacy:",
          json.dumps(meta["meta_legacy_field_leave_one_out_auc"], ensure_ascii=False, sort_keys=True))
    print("    AUC metadata trong từng nguồn:", json.dumps(meta["meta_only_auc_by_source"], ensure_ascii=False, sort_keys=True))
    print(f"    source-only AUC (train priors) = {meta['source_only_auc']:.3f}")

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
    json.dump({**meta, "f1": f1, "pr_auc": ap_},
              open(os.path.join(a.dir, "audit.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
