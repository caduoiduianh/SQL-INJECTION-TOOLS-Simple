"""Kiểm thử hồi quy cho cách đánh giá với ngưỡng chọn trên validation (bản vá Phase 1)."""
import numpy as np
import pandas as pd
import pytest

from sqli.evaluate import best_threshold_at_fpr, metrics_at, report
from sqli.train import compare


def test_threshold_can_abstain_when_scores_reach_one():
    y = [0, 0, 1, 1]
    scores = [1.0, 0.9, 0.8, 0.7]
    threshold = best_threshold_at_fpr(y, scores, max_fpr=0)
    assert threshold > 1.0
    assert metrics_at(y, scores, threshold)["fpr"] == 0
    assert metrics_at(y, scores, threshold)["tp"] == 0


def test_threshold_requires_both_classes():
    with pytest.raises(ValueError, match="both classes"):
        best_threshold_at_fpr([0, 0], [0.1, 0.2])
    with pytest.raises(ValueError, match="both classes"):
        best_threshold_at_fpr([1, 1], [0.3, 0.4])


def test_metrics_validate_input_lengths_labels_and_scores():
    for y, scores in [([0, 1], [0.2]), ([0, 2], [0.1, 0.9]), ([0, 1], [0.1, np.nan]), ([], [])]:
        with pytest.raises(ValueError):
            report(y, scores)
    with pytest.raises(ValueError):
        best_threshold_at_fpr([0, 1], [0.1, 0.9], -0.1)


def test_pr_auc_and_single_class_are_explicit():
    result = report([0, 1, 1, 0], [0.1, 0.9, 0.8, 0.2])
    assert result["pr_auc"] == pytest.approx(1.0)
    result = report([0, 0], [0.1, 0.9])
    assert np.isnan(result["pr_auc"])
    assert np.isnan(result["roc_auc"])
    assert np.isnan(result["recall_at_fpr"])


def test_baseline_threshold_is_chosen_on_validation(tmp_path, monkeypatch):
    tr = pd.DataFrame({"request": ["a", "b"], "label": [0, 1]})
    va = pd.DataFrame({"request": ["a", "b"], "label": [0, 1], "source": ["x", "x"]})
    te = pd.DataFrame({"request": ["a", "b"], "label": [0, 1]})
    monkeypatch.setattr("sqli.train.load_split", lambda _: (tr, va, te))
    monkeypatch.setattr("sqli.train.load_external", lambda _: None)
    monkeypatch.setattr("sqli.train.RuleBaseline.score", lambda self, req: np.array([0.4, 0.3]))
    out = compare("unused", [], [], str(tmp_path / "compare.csv"), only_baseline=True)
    assert (out["threshold"] > 0.4).all()
    assert "pr_auc" in out.columns
