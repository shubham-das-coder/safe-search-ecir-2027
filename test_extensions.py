"""Small deterministic tests. No downloads or corpus indexing."""

import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
import json
import numpy as np
from research import exp09, exp10, exp11, exp12, exp13, exp14, exp15, exp16
from research.probe_report import trajectory
from research.preprocessing import clean
from research.probes import dense_rank
from research.extensions import Reviewed


def example():
    return dict(
        id="a",
        conversation_id="c",
        source="s",
        tier="Correction",
        history=[
            dict(question="Who wrote about London?", answer="London"),
            dict(
                question="Where was the novelist born originally?",
                answer="In the capital.",
            ),
        ],
        question="Not London. Show Paris?",
        gold_passages=["new"],
        stale_passages=["old"],
    )


class Local:
    def search(self, q):
        return np.arange(3), np.array([0.9, 0.6, 0.2])

    def local(self, q, idx):
        return np.array([1.0, 0.2, 0.0]) if "London" in q else np.array([0.1, 1.0, 0.0])

    def history(self, q, turns):
        return np.array([0.2, 0.8])


class ExtensionTests(unittest.TestCase):
    def test_lagged(self):
        x = clean(example())
        cases = list(exp09.variants(x))
        self.assertEqual(
            [len(h) - len(x["history"]) for _, _, h, _ in cases], list(exp09.LAGS)
        )
        self.assertEqual(cases[0][1], x["question"])
        self.assertTrue(all(h[2][0] == x["question"] for _, _, h, _ in cases[1:]))
        self.assertEqual(len(x["history"]), 2)

    def test_reviewed(self):
        x = clean(example())
        result = list(Reviewed(9, {"Correction": {"lag": 5}}).variants(x))
        self.assertEqual(result[0][-1], dict(lag=5, synthetic=False))

    def test_censoring(self):
        fail = dict(success=0, stale_hit10=1, exposure10=0.1)
        ok = dict(success=1, stale_hit10=0, exposure10=0)
        self.assertEqual(trajectory([fail, ok, fail])["relapse"], 1)
        self.assertIsNone(trajectory([fail, ok])["relapse"])
        self.assertIsNone(trajectory([fail])["first"])
        self.assertEqual(trajectory([ok, ok])["relapse"], 0)

    def test_rag(self):
        sets = dict(exp10.evidence(example(), list("abcde"), ["new"]))
        for i in (1, 3, 5):
            ids = sets[f"stale_{i}"]
            self.assertEqual(ids[1], "new")
            self.assertEqual(ids[i - 1], "old")
            self.assertEqual(sum(a != b for a, b in zip(sets["control"], ids)), 1)
        labels = dict(answers=["Paris"], stale_answers=["London"])
        self.assertEqual(exp10.grade("London.", labels)["wrong_topic"], 1)
        self.assertEqual(exp10.grade("Paris!", labels)["exact"], 1)
        self.assertIsNone(exp10.grade("Paris", None)["exact"])

    @patch("research.exp11.corpus", return_value=[dict(doc_id="old", title="London")])
    def test_restoration(self, _):
        cases = {r["tier"]: r for r in exp11.build([example()], {})}
        self.assertEqual(len(cases), 16)
        self.assertEqual(cases["restore_3"]["gold_passages"], ["old"])
        self.assertEqual(cases["continue_3"]["gold_passages"], ["new"])
        self.assertEqual(cases["restore_3"]["stale_passages"], ["new"])
        self.assertNotIn("London", cases["ordinary_1"]["history"][-1]["question"])

    def test_history_control(self):
        cases = {v: h for v, q, h, m in exp12.variants(clean(example()))}
        wc = lambda h: sum(len(s.split()) for t in h for s in t)
        self.assertEqual(wc(cases["cleaned"]), wc(cases["matched"]))
        self.assertNotIn("London", str(cases["cleaned"]))
        self.assertIn("London", str(cases["matched"]))

    def test_paraphrases(self):
        forms = list(exp13.variants(clean(example())))
        self.assertEqual(len(forms), 7)
        self.assertTrue(all("Show Paris?" in q for _, q, _, _ in forms))

    def test_similarity(self):
        self.assertEqual(exp14.similarity(example()["question"]), ("zero", 0.0))
        self.assertEqual(exp14.similarity(example()["question"], 4), ("rated_4", 4))
        with self.assertRaises(ValueError):
            exp14.similarity(example()["question"], 6)

    def test_attempts(self):
        cases = {v: h for v, q, h, m in exp15.variants(clean(example()))}
        self.assertEqual(cases["repeat1"], cases["control1"])
        self.assertEqual(len(cases["repeat5"]), len(cases["control5"]))
        self.assertNotIn("London", cases["control5"][-1][0])

    def test_intervention(self):
        q = example()["question"]
        h = [[q, "OK"]]
        self.assertEqual(exp16.decide("Tell me about London", h)[0], "restore")
        self.assertEqual(exp16.decide("The other one", h)[0], "clarify")
        self.assertEqual(exp16.decide("When?", h)[0], "maintain")
        self.assertEqual(
            exp16.decide("Tell me about London", h, "no_restore")[0], "maintain"
        )
        result = list(exp16.methods(Local(), q, h, 0.5, None, None))
        self.assertEqual(len({r[0] for r in result}), len(result))
        self.assertIn("selective", [r[0] for r in result])

    def test_dense(self):
        import torch

        enc = SimpleNamespace(
            device="cpu", encode=lambda texts: np.array([[1.0, 0.0]], dtype=np.float32)
        )
        mat = torch.tensor([[0.1, 0.3], [0.9, 0.4], [0.2, 0.1]])
        idx, s = next(dense_rank(enc, mat, ["test"]))
        self.assertEqual(idx.tolist(), [1, 2, 0])
