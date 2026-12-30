import pandas as pd

from sqli.context_v2 import augment_v2, extra_contexts
from sqli.preprocess import normalize_text


def test_context_seed():
    items = list(extra_contexts(n=100))
    assert len(items) == 100
    assert items == list(extra_contexts(n=100))
    assert items != list(extra_contexts(seed=99, n=100))


def test_new_samples_do_not_leak():
    a, b = list(extra_contexts(n=2))
    train = pd.DataFrame({"request": [a, "original"], "label": [0, 1]})
    val = pd.DataFrame({"request": [b]})
    out = augment_v2(train, val)
    pd.testing.assert_frame_equal(out.iloc[:2], train)
    assert out.label.iloc[2:].eq(0).all()
    keys = out.request.map(normalize_text)
    assert len(keys) > 3602
    assert keys.is_unique
    assert normalize_text(b) not in set(keys)
    assert len(train) == 2 and len(val) == 1
