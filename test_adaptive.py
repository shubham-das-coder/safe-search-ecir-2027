import unittest
from research.exp25 import policy, features, diagnose, metrics


class AdaptiveTests(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(
            [policy({"x": v}, [0, 1]) for v in [-1, 0, 1]], ["alone", "top1", "top2"]
        )
        self.assertEqual(policy({"x": 1}, [0, 1], "x"), "top1")

    def test_blind(self):
        y = dict(
            question="Not cats. Where do they live?", history=[["cats", "animals"]]
        )
        f = features(y, [1])
        self.assertEqual(f["dependency"], 1)
        self.assertEqual(f, features(dict(y, gold_passages=[4]), [1]))

    def test_unassessed(self):
        a = metrics(list(range(100)), dict(gold_passages=[0], stale_passages=None))
        self.assertIsNone(a["exposure10"])

    def test_rescue(self):
        x = dict(
            question="Not cats. What about dogs?",
            tier="Correction",
            history=[1, 2],
            stale_passages=[4],
        )
        g = {
            v: dict(
                hit10=1,
                stale_hit10=int(i == 1),
                success=int(i != 1),
                exposure10=0.1 if i == 1 else 0,
            )
            for i, v in enumerate(["alone", "top1", "top2"])
        }
        r = diagnose(x, g, "top1", "top1")
        self.assertEqual((r["mixed"], r["excessive"], r["insufficient"]), (1, 1, 1))
