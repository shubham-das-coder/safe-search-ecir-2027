import pytest

from src.analysis import decision
from src.common import METHODS, D, rows
from src.evaluation import METRICS, events, score
from src.experiment import cache_key, freeze
from src.inference import checked
from src.preprocessing import sample, select
from src.prompting import EXTRA, SHARED, prompts
from src.retrieval import Index, build
from src.statistics import bootstrap
from src.validation import validate


class Tokenizer:
    def apply_chat_template(self, messages, **kwargs):
        return messages[0]["content"] + "|" + messages[1]["content"]


@pytest.mark.parametrize(
    "question",
    ["No, I meant WarGames", "Back to The Lion King, who composed the music?"],
)
def test_prompt(question):
    h = [
        dict(question=str(i) + "x" * 200, answer="music", turn_id=i, secret="HIDDEN")
        for i in range(14)
    ]
    r = dict(
        history=h,
        current_question=question,
        tier="HIDDEN",
        answer="HIDDEN",
        gold_ids=["HIDDEN"],
        stale_ids=["HIDDEN"],
        correction="HIDDEN",
    )
    f, recent, a = [prompts(r, m, Tokenizer()) for m in METHODS[1:4]]
    assert f[1] == a[1] < 14 and recent[1] == 2
    assert f[0].split("|")[1] == a[0].split("|")[1]
    assert EXTRA in a[0] and EXTRA not in f[0] and EXTRA not in recent[0]
    assert f[0].startswith(SHARED) and "13xxx" in a[0]
    for p, n in (f, a, recent):
        assert len(p) <= 2048 and question in p and "HIDDEN" not in p
    with pytest.raises(ValueError):
        prompts(r, METHODS[1], Tokenizer(), 1)


@pytest.mark.parametrize(
    "bad", ["", "Answer: blue", "two\nlines", "<think>test", "..."]
)
def test_fallback(bad):
    assert checked("q", bad)["query"] == "q" and checked("q", bad)["fallback"]


def test_missing():
    a = score(dict(gold_ids=["g"], stale_ids=[]), ["g"])
    assert [a[k] for k in METRICS] == [None, 1, None, None, 1, None]
    b = score(dict(gold_ids=[], stale_ids=["s"]), ["s"])
    assert [b[k] for k in METRICS] == [1, None, None, None, None, None]


def test_ranks():
    r = dict(gold_ids=["g"], stale_ids=["s"])
    b = score(r, ["s", "g"])
    a = score(r, ["g"] + ["x"] * 4 + ["s"])
    assert [b[k] for k in METRICS] == [1, 1, 1, 1, 0.5, 0]
    assert a["SafeGold@5"] == 1 and events(b, a, "Correction")["removed_preserved"]
    assert score(r, ["s"])["StaleBeforeGold@5"] == 1
    assert score(r, ["x"] * 9 + ["g"])["MRR@10"] == 0.1
    assert score(r, ["x"] * 10 + ["g"])["MRR@10"] == 0
    assert events(a, score(r, []), "Return-1")["return_miss"]


def test_sampling():
    a = [
        dict(
            query_id=str(i),
            tier="Correction" if i < 50 else "Follow-up",
            gold_ids=["a"],
            stale_ids=["b"],
        )
        for i in range(65)
    ]
    p = sample(a, "pilot")
    assert p == sample(a[::-1], "pilot") and len(p) == 50
    assert sum(r["tier"] == "Follow-up" for r in p) == 15
    assert len(sample(a, "smoke")) == 10 and len(sample(a, "full")) == 65


def test_cache():
    assert cache_key({"rev": 1}, [1]) != cache_key({"rev": 2}, [1])
    assert cache_key({}, [1]) != cache_key({}, [2])


def test_statistics():
    x = [("a", 1), ("a", 1), ("b", -1)]
    assert bootstrap(x) == bootstrap(x) == (1 / 3, -1, 1)
    assert bootstrap([]) == (None, None, None)
    assert bootstrap([("a", 1), ("a", -1)]) == (0, 0, 0)
    t = dict(baseline_stale=5, net_removed=3, net_gold=-1)
    assert decision("pilot", 50, t)["passed"]
    assert decision("pilot", 49, t)["passed"] is None
    with pytest.raises(ValueError):
        freeze({}, None, False)


@pytest.mark.skipif(not (D / "corpus.jsonl").exists(), reason="prepare data first")
def test_release():
    r = validate()
    assert not r["issues"] and not any(r["overlap"].values())
    idx = Index(build())
    assert len(idx.ids) == 434179
    assert [x["doc_id"] for x in idx.search("")] == sorted(idx.ids)[:10]
    assert len(set(h["doc_id"] for h in idx.search("music"))) == 10
    assert len(select("pilot", set(idx.ids))) == 50
    assert len(select("full", set(idx.ids))) == 2659
    complete = select("full", set(idx.ids), all_test_tiers=True)
    assert len(complete) == 3500
    assert len({r["tier"] for r in complete}) == 6
    assert {r["query_id"] for r in complete} == {
        r["query_id"] for r in rows(D / "test.jsonl")
    }
    for s in ("train", "dev", "test"):
        assert len(list(rows(D / (s + ".jsonl")))) == r["counts"][s]


def test_greedy_overrides_model_sampling():
    import torch
    from types import SimpleNamespace
    from src.inference import Engine

    class Inputs(dict):
        def to(self, device):
            self.input_ids = torch.tensor([[1]])
            return self

    seen = {}

    def generate(**kwargs):
        seen.update(kwargs)
        return torch.tensor([[1, 5, 2]])

    engine = Engine.__new__(Engine)
    engine.model = SimpleNamespace(
        device="cpu",
        generation_config=SimpleNamespace(eos_token_id=2, do_sample=True),
        generate=generate,
    )
    engine.tokenizer = SimpleNamespace(
        pad_token_id=0, pad=lambda *a, **kw: Inputs(), decode=lambda *a, **kw: "ok"
    )
    assert engine.generate([([1], "original")])[0]["query"] == "ok"
    assert seen["do_sample"] is False and seen["use_model_defaults"] is False
    assert seen["generation_config"].max_new_tokens == 64 and seen["num_beams"] == 1
