from sqlidata.audit import meta_feature_groups, meta_features, meta_only_diagnostics
from sqlidata.rawhttp import build_raw, parse_raw
from sqlidata.schema import BENIGN, SQLI, Sample


def make_sample(source, label, *, path="/search", body="", ua="test-agent"):
    headers = [("Host", "lab.local"), ("User-Agent", ua)]
    if body:
        headers.append(("Content-Type", "application/x-www-form-urlencoded"))
    raw = build_raw("POST", path, [], headers, body)
    return Sample(source=source, label=label, **parse_raw(raw))


def test_meta_features_are_reported_by_surface_group():
    sample = make_sample("csic2010", BENIGN, body="q=hello&sort=asc")

    groups = meta_feature_groups(sample)

    assert set(groups) == {"method", "path", "headers", "request_shape", "length"}
    assert groups["method"] == {"method": "POST"}
    assert groups["path"] == {"path": "/search"}
    assert groups["headers"]["host"] == "lab.local"
    assert groups["request_shape"]["form_field_count"] == 2
    assert groups["length"]["body_len"] == len("q=hello&sort=asc")
    assert "raw_len" in meta_features(sample)


def test_meta_diagnostics_use_train_source_priors_and_report_ablation():
    train = [
        make_sample("csic2010", BENIGN),
        make_sample("csic2010", BENIGN),
        make_sample("srbh2020", SQLI),
        make_sample("srbh2020", SQLI),
    ]
    test = [
        make_sample("csic2010", BENIGN),
        make_sample("csic2010", SQLI),
        make_sample("srbh2020", BENIGN),
        make_sample("srbh2020", SQLI),
    ]

    report = meta_only_diagnostics(train, test)

    assert set(report["meta_feature_auc"]) == {
        "all", "legacy", "method", "path", "headers", "request_shape", "length"
    }
    assert report["meta_only_auc"] is not None
    assert report["meta_only_auc_by_source"] == {"csic2010": 0.5, "srbh2020": 0.5}
    assert report["source_sqli_rates_train"] == {"csic2010": 0.0, "srbh2020": 1.0}
    assert report["source_only_auc"] == 0.5
    assert set(report["meta_feature_auc_by_source"]["csic2010"]) == set(report["meta_feature_auc"])
    assert set(report["meta_legacy_field_leave_one_out_auc"]) == {
        "method", "path", "ua", "ctype", "where", "host", "nparams", "ua_len", "qname"
    }


def test_legacy_leave_one_out_identifies_path_as_leaking_field():
    train = [
        make_sample("srbh2020", BENIGN, path="/normal")
        for _ in range(4)
    ] + [
        make_sample("srbh2020", SQLI, path="/inject")
        for _ in range(4)
    ]
    test = [
        make_sample("srbh2020", BENIGN, path="/normal"),
        make_sample("srbh2020", BENIGN, path="/normal"),
        make_sample("srbh2020", SQLI, path="/inject"),
        make_sample("srbh2020", SQLI, path="/inject"),
    ]

    report = meta_only_diagnostics(train, test)

    assert report["meta_feature_auc"]["legacy"] == 1.0
    assert report["meta_legacy_field_leave_one_out_auc"]["path"] == 0.5
    assert report["meta_legacy_field_auc_change"]["path"] == -0.5
