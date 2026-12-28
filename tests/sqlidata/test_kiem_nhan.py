import csv

import pytest

from scripts import kiem_nhan as review
from scripts.tap_vang import labels


def test_review_matches_by_id_and_keeps_other_separate(tmp_path, capsys):
    rows = [dict(id=str(i), split=split, source=src, label=y, raw=f"GET /{i}")
            for i, (split, src, y) in enumerate(review.GROUPS)]
    out = tmp_path / "review"
    review.prepare(out, rows)
    path = out / review.SHEET
    assert labels(path, "review_label", rows, allow_blank=True) == {}
    with pytest.raises(ValueError, match="nhãn"):
        labels(path, "review_label", rows)
    with path.open("w", newline="") as f:
        csv.writer(f).writerows([["id", "raw", "review_label"], ["2", "GET /2", "0"],
                                 ["0", "GET /0", "0"], ["1", "GET /1", "1"]])
    review.report(rows, labels(path, "review_label", rows))
    assert capsys.readouterr().out.count("0/1 bất đồng") == 3
    with pytest.raises(FileExistsError):
        review.prepare(out, rows)


@pytest.mark.parametrize("k,bound", [(0, 0.0582), (1, 0.0914), (2, 0.1206), (50, 1)])
def test_upper95(k, bound):
    assert review.upper95(k, 50) == pytest.approx(bound, abs=0.00005)
