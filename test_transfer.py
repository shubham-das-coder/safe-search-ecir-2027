"""Unit tests that run without local model weights or corpora."""

import unittest
from research.sweep import select, queries, evaluate
from research.exp20 import candidates, choose, methods
from research.extraction import extract


class TransferTests(unittest.TestCase):
    def test_chronology_and_stability(self):
        h = ["a", "b", "c", "d", "e"]
        self.assertEqual(select(h, [2, 0, 3, 2, 1], 2), ["a", "c"])
        self.assertEqual(select(h, [2, 0, 3, 2, 1], 7), h)
        with self.assertRaises(AssertionError):
            select(h, [3, 4], 2)

    def test_turn_budget(self):
        x = dict(
            history=[["one", "a"], ["two", "b"], ["three", "c"]], question="Correction"
        )
        q = queries(x, [3, 0, 2])
        self.assertEqual(q["top1"], "one a\nCorrection")
        self.assertEqual(q["top2"], "one a\nthree c\nCorrection")
        self.assertEqual(q["top5"], q["all"])
        self.assertEqual(q["recent2"], "two b\nthree c\nCorrection")
        self.assertEqual(q["alone"], "Correction")

    def test_orientation_and_abstention(self):
        q = "Not paper tickets. Show my receipt."
        p = candidates(q)
        self.assertIn(("paper tickets", "Show my receipt"), p)
        v = {"paper tickets": -0.2, "Show my receipt": 0.5}
        self.assertEqual(choose(q, p, v)["intended"], "Show my receipt")
        self.assertEqual(
            choose(q, p, {k: -t for k, t in v.items()})["intended"], "paper tickets"
        )
        self.assertFalse(choose(q, p, dict.fromkeys(v, 0.1))["accepted"])
        self.assertEqual(candidates("What is this? Show all receipts."), [])
        self.assertEqual(choose(q, [], {})["intended"], q)

    def test_frozen_rule_priority(self):
        q = "Not Minneapolis. Where is New York?"
        self.assertTrue(extract(q).topics)
        res = methods(q, {"pairs": [], "values": {}})
        self.assertEqual(res["augmented"], res["rule"])
        self.assertFalse(res["semantic"]["accepted"])

    def test_stale_and_gold(self):
        x = dict(gold_passages=[2], stale_passages=[7])
        self.assertEqual(evaluate(list(range(100)), list(range(100)), x)["success"], 0)
        x["stale_passages"] = [99]
        self.assertEqual(evaluate(list(range(100)), list(range(100)), x)["success"], 1)
        with self.assertRaises(AssertionError):
            evaluate([0] * 100, list(range(100)), x)
