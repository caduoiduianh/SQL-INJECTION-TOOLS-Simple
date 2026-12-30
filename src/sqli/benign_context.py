"""Extra synthetic benign contexts for training only. No stress examples."""
import random

import pandas as pd

from sqlidata.adapters import hardneg as h
from sqlidata.adapters.httpparams import embed


def generate(n=3600, seed=902):
    rng = random.Random(seed)
    choose = rng.choice
    values = []
    for i in range(n):
        ticket = str(rng.randrange(100, 100000))
        note = choose(["", " ", " #", " - ", " / ", " (", " ref ", " v."]) + ticket
        if i % 3 == 0:
            name = choose(h.APOS_NAMES + h.EN_CONTRACTIONS + h.BOOK_TITLES)
            value = choose(["", "", choose(h.VN_NAMES) + " ", "Ms. ", "Dr. "]) + name
        elif i % 3 == 1:
            value = choose(h.SQL_WORDS_BENIGN) + choose(["", "", " " + choose(h.VN_WORDS), choose(h.SUFFIX_EN)])
        else:
            token = "".join(choose(h.PASSWORDS_CHARS) for _ in range(rng.randint(6, 20)))
            mark = choose(["--", "#", ";", "'", "!", "_", "/*", "*/", "(", ")"])
            value = choose([choose(h.SYMBOLS + h.SYMBOLS_MORE), token + mark, mark + token,
                            token[:4] + mark + token[4:], choose(h.VN_WORDS) + " " + mark])
        values.append(embed(value + note))
    return list(dict.fromkeys(values))


def augment(train, val):
    seen = set(train.request) | set(val.request)
    extra = [raw for raw in generate() if raw not in seen]
    return pd.concat([train[["request", "label"]], pd.DataFrame({"request": extra, "label": 0})],
                     ignore_index=True)
