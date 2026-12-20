import pytest

from evaluation.study import detector
from select_topics import sweep, select, bootstrap


def test_threshold_ties_and_unknown():
    data = [dict(label=y, similarity=s) for y,s in
            [(True,.6), (False,.78), (None,.75), (True,.8)]]
    row, = sweep(data, [.78])
    assert (row["change"], row["same"], row["labeled"]) == (2, 2, 3)
    assert row["precision"] == 1 and row["recall"] == .5
    assert row["macro_f1"] == pytest.approx(2/3)
    reference, = detector([(r["label"], r["similarity"]) for r in data
                           if r["label"] is not None], [.78])
    assert row["change_f1"] == reference["f1"]


def test_balance_constraint():
    topi = [dict(label=i<2, similarity=i/10) for i in range(10)]
    qrecc = [dict(label=None, similarity=i/10) for i in range(10)]
    grid, best, change = select(topi, qrecc)
    assert .2 < best <= .3 and .1 < change <= .2
    assert sum(r["selected"] for r in grid) == 1
    assert "macro_f1" not in sweep(qrecc, [best])[0]


def test_paired_bootstrap():
    data = [dict(qid=f"a:b:{c}:{i}", label=i==1, similarity=.6+i*.1)
            for c in range(3) for i in (1,2)]
    score, delta = bootstrap(data, .78)
    assert score["low"] == score["high"] == 1
    assert delta["low"] == delta["high"] == 0
