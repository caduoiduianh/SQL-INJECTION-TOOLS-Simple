from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from sqli import model_io

APP = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(model_io, "DEFAULT_MODEL_PATH", str(tmp_path / "missing.joblib"))
    return AppTest.from_file(str(APP), default_timeout=15)


def test_exact_threshold_until_slider_changes_and_after_reset(app, monkeypatch):
    detector = model_io.Detector(pipeline=Mock(), threshold=0.034782715141773224)
    # Trên ngưỡng thật nhưng dưới 3,48% nếu làm tròn trước khi so sánh.
    detector.pipeline.predict_proba.return_value = np.array([[0.96521, 0.03479]])
    monkeypatch.setattr(model_io, "load_detector", lambda path: detector)
    app.run()
    assert not app.exception
    assert app.metric[1].value == "3,48%"
    assert app.metric[2].value == "Trung bình"
    app.slider[0].set_value(3.49).run()
    assert app.metric[2].value == "Bình thường"
    app.slider[0].set_value(3.48).run()
    assert app.metric[2].value == "Bình thường"
    app.sidebar.button[0].click().run()
    assert app.metric[2].value == "Trung bình"


def test_missing_model_uses_validation_baseline(app):
    app.run()
    assert not app.exception
    assert app.metric[1].value == "92,50%"
    assert app.slider[0].value == 92.5


def test_tieu_de_dau_hieu(app):
    app.session_state["raw"] = "GET /?q=union+select HTTP/1.1"
    app.run()
    assert not app.exception
    assert list(app.table[0].value.columns) == ["Dấu hiệu", "Số lần"]


@pytest.fixture
def upload(app, monkeypatch):
    score = Mock(side_effect=lambda requests: np.zeros(len(requests)))
    monkeypatch.setattr(model_io.Detector, "score", score)
    app.session_state["raw"] = ""

    def run(name, text):
        app.session_state["log_name"] = name
        app.session_state["log_text"] = text
        app.run()
        assert not app.exception
        return app, score

    return run


def test_csv_only_scores_request_column(upload):
    raw = "POST /orders HTTP/1.1\nHost: example.org\n\nitems=a,b"
    _, score = upload("log.CSV", f'label,request,source\n0,"{raw}",shop\n1,,empty\n0,NA,test')
    score.assert_called_once_with([raw, "NA"])


def test_csv_missing_request_column(upload):
    app, score = upload("log.csv", "label,source\n0,shop")
    assert any("cột 'request'" in error.value for error in app.error)
    score.assert_not_called()


@pytest.mark.parametrize("name", ["log.txt", "log.log"])
def test_plain_logs_keep_request_boundaries(upload, name):
    first = "GET / HTTP/1.1\nHost: example.org"
    second = "GET /orders HTTP/1.1"
    _, score = upload(name, first + "\n\n" + second)
    score.assert_called_once_with([first, second])


@pytest.mark.parametrize("name,text", [
    ("empty.txt", "  \n"), ("empty.csv", ""), ("blank.csv", "request,label\n  ,0\n,1"),
])
def test_empty_log_skips_scoring(upload, name, text):
    app, score = upload(name, text)
    assert any("không có request" in info.value for info in app.info)
    score.assert_not_called()
