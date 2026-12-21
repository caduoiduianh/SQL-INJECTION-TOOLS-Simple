from urllib.parse import quote

import numpy as np
import pandas as pd
import pytest

from sqli.benign_context import augment, generate
from sqli.features import FEATURE_NAMES, handcrafted
from sqli.preprocess import prepare


def test_generator_seed():
    batch = generate(60)
    assert len(batch) == len(set(batch)) == 60
    assert batch == generate(60)
    assert batch != generate(60, seed=72)


def test_augment_only_train():
    a, b = generate(2)
    train = pd.DataFrame({"request": [a, "original"], "label": [0, 1]})
    val = pd.DataFrame({"request": [b], "label": [0]})
    out = augment(train, val)
    assert len(out) > 3000
    assert out.request.is_unique
    assert b not in set(out.request)
    assert out.label.iloc[2:].eq(0).all()
    pd.testing.assert_frame_equal(out.iloc[:2], train)
    assert len(val) == 1


@pytest.mark.parametrize("value", ["O'Brien", "M7!q#L;w'(39)", "/* note /* sous-note */ fin */"])
@pytest.mark.parametrize("layers", [3, 4])
def test_benign_feature_input(value, layers):
    encoded = value
    for _ in range(layers):
        encoded = quote(encoded, safe="")
    assert prepare(encoded).decoded == value
    features = dict(zip(FEATURE_NAMES, handcrafted(encoded)))
    assert features["layers"] == layers
    assert features["quote_count"] == value.count("'")
    assert np.isfinite(list(features.values())).all()
