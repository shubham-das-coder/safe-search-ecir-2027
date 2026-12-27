import unittest
from research.preprocessing import *
from research.reranking import penalty, norm, np
from research.retrieval import fuse, top
from research.evaluation import metrics
from research.statistics import paired, holm
from research.experiments import variants


class Research(unittest.TestCase):
    def test_integrity(self):
        for split, n in zip(("train", "dev", "test"), [1790, 1783, 4429]):
            xs = benchmark(split)
            self.assertEqual(n, len(xs))
            self.assertEqual(n, len({x["id"] for x in xs}))
            for x in xs:
                self.assertFalse(set(x["stale_passages"]) & set(x["gold_passages"]))
        self.assertEqual(
            sum(
                sum(1 for _ in open_file(p))
                for p in Path("data/corpus").glob("*.jsonl")
            ),
            670821,
        )

    def test_extract(self):
        for phrase in ["not", "instead of", "rather than", "I don't mean"]:
            self.assertEqual(
                extract(f"Show Paris, {phrase} London?").topics, ("London",)
            )
        p = extract(
            "wait, not the sea lion, and not the blue whale either. i mean the seal: where?"
        )
        self.assertEqual(p.topics, ("the sea lion", "the blue whale"))
        self.assertTrue(p.intended.startswith("i mean"))
        for q in [
            "not him. show Paris",
            "Is it not cold?",
            "not only Paris. Tell me more",
        ]:
            self.assertFalse(extract(q).topics)

    def test_reproducible(self):
        x = benchmark("test")
        a = stratify(x, 100)
        self.assertEqual(a, stratify(x, 100))
        self.assertEqual(len(a), 100)
        self.assertEqual(
            {(i["source"], i["tier"]) for i in a}, {(i["source"], i["tier"]) for i in x}
        )
        self.assertEqual(
            paired([("a", 1, 0), ("b", 0, 1)]), paired([("a", 1, 0), ("b", 0, 1)])
        )

    def test_leakage(self):
        x = benchmark("dev")[0]
        self.assertEqual(
            clean(x),
            clean(dict(x, gold_passages=["poison"], stale_passages=["poison"])),
        )
        self.assertFalse(set(clean(x)) & {"gold_passages", "stale_passages"})

    def test_scores(self):
        self.assertTrue(np.allclose(norm([1, 1]), [0, 0]))
        self.assertTrue(np.allclose(norm([-4, 0, 4]), [0, 0.5, 1]))
        self.assertAlmostEqual(penalty(0.9, 0.5, 0.4, 0.2), 0.86)
        self.assertEqual(fuse([[1, 2], [3, 2]])[0][0], 2)
        self.assertEqual(list(top(np.array([0, 1, 1]))), [1, 2, 0])
        ps = [dict(p=0.01), dict(p=0.03)]
        holm(ps)
        self.assertEqual([r["holm"] for r in ps], [0.02, 0.03])

    def test_metrics(self):
        m = metrics(["s", "a"], dict(gold_passages=["a", "b"], stale_passages=["s"]))
        self.assertEqual(
            (m["mrr10"], m["exposure5"], m["stale_hit1"], m["recall5"]),
            (0.5, 0.2, 1, 0.5),
        )
        self.assertAlmostEqual(m["ndcg5"], 0.386852807)
        for x, value in [
            ({}, None),
            ({"stale_passages": []}, None),
            ({"stale_passages": [], "confirmed_empty": True}, 0),
        ]:
            self.assertEqual(
                metrics([], dict(x, gold_passages=["a"]))["exposure5"], value
            )

    def test_state(self):
        h = [["Not Paris. Tell me about Lyon", "France"]]
        self.assertEqual(state(h, "What about Paris?")[1], [])
        self.assertEqual(state(h, "What about Madrid?")[1], ["Paris"])
        self.assertEqual(
            [context("", v).count("sea lion") for v in synthetic(h, "sea lion")],
            [0, 1, 2, 3],
        )

    def test_rewrite_boundary(self):
        self.assertFalse(
            extract(
                "Tell me about Georgia, not Delhi, I meant Hyderabad: when did it open?"
            ).topics
        )
        self.assertFalse(
            extract("Not the sea lion. And not the blue whale. What is a seal?").topics
        )
        q = "Show Paris, not London?"
        self.assertEqual(len(neutral(q, extract(q)).split()), len(q.split()))

    def test_factorial_no_label_access(self):
        class Recorder:
            last_ms = 0

            def search(self, text):
                self.queries.append(text)
                return np.arange(100), np.ones(100)

        engine = Recorder()
        engine.queries = []
        x = dict(
            question="Not London. Show Paris?",
            tier="Correction",
            history=[["Who?", "Smith"]],
        )
        runs = list(variants(x, [2], engine, 0))
        self.assertEqual(
            [r[1] for r in runs],
            ["explicit", "implicit", "explicit_alone", "implicit_alone"],
        )
        self.assertEqual(
            engine.queries,
            [
                "Who? Smith\nNot London. Show Paris?",
                "Who? Smith\nShow Paris?",
                "Not London. Show Paris?",
                "Show Paris?",
            ],
        )

    def test_clustered_difference_in_differences(self):
        from research.statistics import contrasts

        rs = [
            dict(
                id=i,
                conversation="shared",
                variant=v,
                metrics=dict(exposure10=z, mrr10=0, stale_hit10=0),
            )
            for i in [1, 2]
            for v, z in zip(
                ["explicit", "implicit", "explicit_alone", "implicit_alone"],
                [0.5, 0.1, 0.3, 0.2],
            )
        ]
        result = contrasts(2, rs)[2]
        self.assertAlmostEqual(result["delta"], 0.3)
        self.assertEqual(result["clusters"], 1)
        self.assertIsNone(result["p"])


def open_file(p):
    with p.open("rb") as f:
        yield from f
