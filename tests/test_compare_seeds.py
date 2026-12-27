import numpy as np
import pandas as pd
import pytest

import sqli.train as t
from sqli.models import make_model
from sqli.train import compare


def test_moi_seed_chi_huan_luyen_mot_lan(tmp_path, monkeypatch):
    d = pd.DataFrame({"request": ["GET /?q=1' or 1=1-- HTTP/1.1", "GET /?q=ao HTTP/1.1"] * 6,
                      "label": [1, 0] * 6, "source": ["a", "a", "b", "b"] * 3})
    monkeypatch.setattr("sqli.train.load_split", lambda _: (d, d, d))
    monkeypatch.setattr("sqli.train.load_external", lambda _: d)
    goi = []
    goc = t.build_pipeline
    monkeypatch.setattr(t, "build_pipeline", lambda *a, **k: goi.append(k["seed"]) or goc(*a, **k))
    out = tmp_path / "c.csv"
    res = compare("unused", ["A"], ["logreg"], str(out), seeds=[1, 2])
    assert goi == [1, 2]
    assert not res.duplicated(["model", "features", "split", "seed"]).any()
    assert (tmp_path / "c_tong_hop.csv").exists()


@pytest.mark.parametrize("seed", [1, 2])
def test_seed_duoc_truyen_vao_mo_hinh(seed):
    y = np.array([0, 1])
    assert make_model("rf", y, seed=seed).get_params()["random_state"] == seed
    assert make_model("xgb", y, seed=seed).get_params()["random_state"] == seed
