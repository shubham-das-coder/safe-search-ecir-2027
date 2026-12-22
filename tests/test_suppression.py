import csv

from src.gpu import vector
import pytest

from src import suppression as s
from src.retrieval import Index, tokens


class Tiny:
    ids = ["apollo 12", "apollo 13", "unrelated 13", "venus"]
    search = Index.search

    def scores(self, text):
        return vector(
            [sum(w in doc.split() for w in tokens(text)) for doc in self.ids],
        )


def test_context_and_overlap():
    fixed, adaptive, details = s.selective(Tiny(), "Apollo 12", ["Apollo 13"])
    assert fixed.tolist() == [0, 1, 0, 0]
    assert adaptive.tolist() == [0, 0.5, 0, 0]
    assert details[0]["shared"] == ["apollo"]
    fixed, adaptive, _ = s.selective(Tiny(), "Apollo 12", ["Apollo", "Venus"])
    assert fixed.tolist() == adaptive.tolist() == [0, 0, 0, 1]


def test_fixed_grid_matches_original_search():
    idx = Tiny()
    for weight in s.GRID:
        expected = idx.search("Apollo", ["Apollo 13"], weight)
        result = s.rank(idx, idx.scores("Apollo"), idx.scores("Apollo 13") / 2, weight)
        assert result == [r["doc_id"] for r in expected]
    assert s.rank(idx, idx.scores("Apollo"), vector([0] * 4), 0.5) == idx.ids


def test_select_with_gold_guard():
    def row(p, safe, gold):
        return dict(
            method="E7",
            tier="overall",
            penalty=p,
            **{"SafeGold@5": safe, "GoldHit@5": gold, "StaleHit@5": 0},
        )

    assert s.choose([row(0, 10, 40), row(0.1, 20, 40), row(0.2, 30, 39)]) == 0.1


@pytest.mark.parametrize("backend", ["local", "ida"])
def test_replay_freezes_development(tmp_path, monkeypatch, backend):
    monkeypatch.setattr(s, "build", lambda: tmp_path)
    monkeypatch.setattr(s, "Index", lambda path: Tiny())
    s.save(tmp_path / "index.json", {})
    run = tmp_path / "source"
    run.mkdir()
    (run / "COMPLETE").touch()
    s.save(
        run / "generated_queries.jsonl",
        [
            dict(
                query_id="a",
                method="contrastive",
                query="Apollo 12",
                negatives=[],
            )
        ],
        True,
    )

    def prepare(split):
        s.save(
            run / "manifest.json",
            dict(model={"backend": backend}, retrieval={}, split=split, selected=["a"]),
        )
        s.save(
            run / "inputs.jsonl",
            [
                dict(
                    query_id="a",
                    split=split,
                    tier="Correction",
                    conversation_id="c",
                    gold_ids=["apollo 12"],
                    stale_ids=["apollo 13"],
                )
            ],
            True,
        )

    prepare("dev")
    dev = s.replay(run, root=tmp_path)
    selection = dev / "selection.json"
    prepare("test")
    with pytest.raises(ValueError, match="frozen"):
        s.replay(run, root=tmp_path)
    test = s.replay(run, selection, tmp_path)
    assert not (test / "selection.json").exists()
    with (test / "per_query_metrics.csv").open() as f:
        results = list(csv.DictReader(f))
    main = [r for r in results if not r["method"].endswith("_reference")]
    assert {r["method"] for r in main} == {"E7", "E8", "E9"}
    assert all(float(r["penalty"]) == s.read(selection)["penalty"] for r in main)
    assert {r["method"] for r in results if r not in main} == {
        "E8_reference",
        "E9_reference",
    }
