import json
import sys

import pytest

from sqli import train
from sqli.features import build_features
from sqli.model_io import load_detector


@pytest.mark.parametrize("mode", ["B", "AB"])
@pytest.mark.parametrize("name,gram,limit,minimum", [
    ("base", (2, 5), 50000, 2),
    ("short", (1, 3), 20000, 1),
    ("compact", (2, 5), 20000, 2),
])
def test_vectorizer(mode, name, gram, limit, minimum):
    features = build_features(mode, tfidf=name)
    vec = features if mode == "B" else dict(features.transformer_list)["B"]
    assert (vec.ngram_range, vec.max_features, vec.min_df) == (gram, limit, minimum)
    assert vec.analyzer == "char" and vec.sublinear_tf


def test_preserve_existing_api():
    assert build_features("B", False, 77).max_features == 77
    assert build_features("B", max_tfidf=55, tfidf="short").max_features == 55
    assert build_features("B").get_params() == build_features("B", tfidf="base").get_params()
    assert build_features("B", tfidf="short").max_features == 20000
    assert build_features("A", tfidf="short").transform(["hello"]).shape == (1, 16)
    with pytest.raises(ValueError):
        build_features("B", tfidf="unknown")


@pytest.mark.parametrize("name,gram", [("short", (1, 3)), ("compact", (2, 5))])
def test_tfidf_cli_on_sample(name, gram, tmp_path, monkeypatch):
    from pathlib import Path

    data = Path(__file__).resolve().parents[1] / "data" / "sample"
    output = tmp_path / "example.joblib"
    monkeypatch.setattr(sys, "argv", ["train", "train-xgb", "--data", str(data), "--mode", "AB",
                                      "--tfidf", name, "--out", str(output)])
    train.main()
    meta = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
    assert meta["tfidf"] == name
    assert meta["threshold_chosen_on"] == "val"
    det = load_detector(output)
    vec = dict(det.pipeline.named_steps["features"].transformer_list)["B"]
    assert vec.ngram_range == gram
    assert det.score(["hello"]).shape == (1,)


def test_short_matches_issue8_experiment():
    rows = ["Hello world", "Vietnam 2026", "test"]
    previous = build_features("AB", max_tfidf=20000)
    dict(previous.transformer_list)["B"].set_params(ngram_range=(1, 3), min_df=1)
    expected = previous.fit_transform(rows)
    actual = build_features("AB", tfidf="short").fit_transform(rows)
    assert actual.shape == expected.shape
    assert (actual != expected).nnz == 0
