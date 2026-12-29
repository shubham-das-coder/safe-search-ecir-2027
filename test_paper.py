import unittest
import numpy as np
from research.exp17 import forms, protected
from research.paper_metrics import temporal, transitions, fit, aggregate
from research.annotation import f1
from research.evaluation import metrics
from research.report17 import diagnose
from research.annotation import validate
from unittest.mock import patch


class PaperTests(unittest.TestCase):
    def test_joint_vs_first(self):
        labels = dict(gold_passages=["g"], stale_passages=["s"])
        r = diagnose(["g", "s"], labels)
        self.assertEqual((r["gold_first10"], r["joint10"], r["mixed10"]), (1, 0, 1))
        self.assertEqual(diagnose(["s"], labels)["no_gold100"], 1)
        self.assertEqual(diagnose(["x"] * 10 + ["g"], labels)["gold_below10"], 1)

    def test_review_validation(self):
        x = dict(
            id="one",
            source="demo",
            tier="Correction",
            conversation_id="conv",
            question="No, x",
            history=[],
        )
        row = dict(
            id="one",
            question=x["question"],
            history=[],
            intended=["x"],
            rejected=[],
            useful=[],
            obsolete=[],
            action="uncertain",
        )
        with patch("research.annotation.rows", return_value=[row]):
            p = "demo.jsonl"
            self.assertEqual(validate(p, {"one": x})["one"], row)
            row["intended"] = ["absent"]
            with self.assertRaises(ValueError):
                validate(p, {"one": x})

    def test_controls(self):
        x = dict(
            id="X",
            question="Not Minneapolis. Where is New York?",
            history=[["Minneapolis", "city"], ["New York", "city"], ["last", "turn"]],
        )
        q = forms(x, [2, 1, 3])
        self.assertNotIn("Minneapolis", q["cleaned_intent"])
        self.assertIn("Minneapolis", q["nearby"])
        self.assertIn("last", q["ce_top2"])
        self.assertNotIn("New York city", q["ce_top2"])
        self.assertEqual(q["cleaned"].count("\n"), q["nearby"].count("\n"))
        self.assertEqual(q["random"].count("\n"), q["nearby"].count("\n"))
        self.assertEqual(q, forms(x, [2, 1, 3]))
        x["history"] = [["Minneapolis", "city"]]
        self.assertNotIn("nearby", forms(x, [1]))

    def test_protection(self):
        raw = [4, 3, 2]
        self.assertEqual(protected(raw, [1, 3, 2], [[3, 2, 1]], 1)[0], 1)
        self.assertEqual(protected(raw, [3, 2, 1], [[3, 2, 1]], 1)[0], 0)
        self.assertEqual(protected(raw, [1, 3, 2], [[3, 2, 1]], 0)[0], 0)

    def test_trajectories(self):
        success = dict(success=1, stale_hit10=0, hit10=1, exposure10=0)
        mixed = dict(success=0, stale_hit10=1, hit10=1, exposure10=0.2)
        miss = dict(success=0, stale_hit10=0, hit10=0, exposure10=0)
        r = temporal([mixed, success, miss], [0, 1, 5])
        self.assertEqual(
            (r["first_later"], r["gold_loss"], r["stale_relapse"]), (1, 1, 0)
        )
        self.assertAlmostEqual(r["exposure_time_average"], 0.02)
        self.assertIsNone(temporal([success, mixed], [0, 1])["recovered"])
        self.assertIsNone(temporal([miss, success], [0, 1])["sustained"])
        self.assertEqual(temporal([miss, mixed], [0, 1])["gold_always_mixed"], 1)

    def test_missing_labels(self):
        m = metrics(["a"], dict(gold_passages=["a"], stale_passages=[]))
        m["success"] = None
        self.assertIsNone(aggregate([m])["success"])
        self.assertIsNone(aggregate([m])["exposure10"])
        self.assertEqual(aggregate([m])["hit10"], 1)
        self.assertIsNone(transitions([0, 0], [1, 0])["loss_rate"])
        self.assertEqual(transitions([0, 0], [1, 0])["gain_rate"], 0.5)

    def test_cluster_regression(self):
        X = np.column_stack([np.ones(8), np.arange(8)])
        b, se, z = fit(X, 1 + 2 * np.arange(8), [0, 0, 1, 1, 2, 2, 3, 3])
        self.assertTrue(np.allclose(b, [1, 2]))
        self.assertTrue(np.allclose(se, 0))
        self.assertGreater(z, 3)

    def test_agreement(self):
        self.assertAlmostEqual(f1(["a", "a"], ["a"]), 2 / 3)
        self.assertEqual(f1([], []), 1)
        self.assertEqual(f1(["x"], []), 0)
