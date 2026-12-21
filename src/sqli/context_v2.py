"""Issue 9: diversify benign context without changing existing data or v1."""
import random

import pandas as pd

from sqlidata.adapters import hardneg as h
from sqlidata.adapters.httpparams import embed

from .benign_context import generate
from .preprocess import normalize_text


def extra_contexts(seed=903, n=1800):
    """Half punctuation, one quarter names, one quarter ordinary text."""
    r = random.Random(seed)
    pick = r.choice
    for i in range(n):
        word = pick(h.VN_WORDS + h.FREE_TEXT)
        if i % 4 < 2:
            token = "".join(pick(h.PASSWORDS_CHARS) for _ in range(r.randint(7, 18)))
            mark = pick(["#", "--", ";", "'", "!", "()", "@", "/", "*", ":"])
            core = pick([token, pick(h.SYMBOLS + h.SYMBOLS_MORE), word])
            text = pick([mark + core + mark, core + " " + mark + " " + word,
                         token[:3] + mark + token[3:], core + mark + str(r.randrange(1, 999))])
        elif i % 4 == 2:
            text = pick(h.APOS_NAMES + h.EN_CONTRACTIONS) + pick([" ", " / ", " - "]) + pick(h.VN_NAMES)
        else:
            text = pick(h.SQL_WORDS_BENIGN) + " " + word
        yield embed(text)


def augment_v2(train, val):
    # Block exact and normalized duplicates. Never use validation labels.
    seen = {normalize_text(x) for frame in (train, val) for x in frame.request}
    extra = []
    for raw in [*generate(), *extra_contexts()]:
        key = normalize_text(raw)
        if key and key not in seen:
            extra.append(raw)
            seen.add(key)
    return pd.concat([train[["request", "label"]], pd.DataFrame({"request": extra, "label": 0})],
                     ignore_index=True)
