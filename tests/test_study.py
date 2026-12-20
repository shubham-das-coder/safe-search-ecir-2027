import pytest

from evaluation.contrasts import contrasts
from evaluation.study import summarize, length_band, detector
from rag import DEFAULT_THRESHOLD, STUDY_MODES, queries
import numpy as np


def test_interaction_and_sparse_groups():
    rows = [(cid,n,s,d) for cid in range(4) for n,s,d in
            [(1,"same",.2), (1,"change",.1), (7,"same",.1), (7,"change",-.4)]]
    data = {r["contrast"]:r for r in contrasts(rows, 100)}
    assert data["interaction"]["estimate"] == pytest.approx(-.4)
    assert data["interaction"]["ci_high"] == pytest.approx(-.4)
    sparse = list(contrasts(rows[:1], 50))
    assert sparse[0]["ci_low"] is None and sparse[-1]["estimate"] is None


def test_matched_windows_turn_gaps_and_prior_changes():
    scores = {mode: {"mrr10": int(mode=="question")} for mode in STUDY_MODES}
    records = {str(i):dict(scores=scores, cid=i, status="change", similarity=.5,
                            n=n, turn=n+4, prior=4) for i,n in enumerate([1,9,10,11])}
    tables = summarize(records, (), 30)
    assert all(r["questions"]==2 for r in tables["windows"])
    assert tables["turn"][0]["group"] == 5
    assert tables["prior_changes"][0]["group"] == 3
    assert tables["overview"][0]["harm_pct"]==100
    assert "detector" not in tables
    assert [length_band(i) for i in (1,4,7,10,13,20)]==["01-03","04-06","07-09","10-12","13+","13+"]


def test_detector_and_windows():
    class Fake:
        def encode(self, texts):
            return np.ones((len(texts),1))
    variants,_ = queries("now",list("abcdefghijk"),DEFAULT_THRESHOLD,Fake(),True)
    assert set(variants)==set(STUDY_MODES)
    assert variants["recent"]=="now k j i"
    assert variants["last_10"]=="now k j i h g f e d c b"
    assert variants["adaptive_0.80"] == variants["adaptive"]
    assert detector([(True,.79),(False,.80)], [DEFAULT_THRESHOLD])[0]["f1"]==1
