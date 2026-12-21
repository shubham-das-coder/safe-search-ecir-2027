import json
import sqlite3
from types import SimpleNamespace

import pytest

from src import answers
from src.common import rows, save


def test_reader_resume_and_evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(answers, "D", tmp_path)
    save(
        tmp_path / "corpus.jsonl",
        [dict(doc_id="x", title="Title", section="", text="Fact")],
        True,
    )
    hits = [dict(doc_id="x", score=2, rank=1), dict(doc_id="y", score=1, rank=2)]
    save(tmp_path / "retrieval_results.jsonl", [dict(hits=hits)], True)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE done(method,q,g,h)")
    selected = []
    for q in ["one", "two", "three"]:
        selected.append(
            dict(
                query_id=q,
                history=[],
                current_question=q,
                tier="Correction",
                conversation_id="c",
                gold_ids=["secret"],
            )
        )
        g = dict(query_id=q, method="raw_query", query="rewrite", fallback=None)
        db.execute(
            "INSERT INTO done VALUES (?,?,?,?)",
            (
                "raw_query",
                q,
                json.dumps(g),
                json.dumps(dict(hits=hits if q != "three" else [])),
            ),
        )

    def render(messages, **kwargs):
        payload = messages[-1]["content"]
        assert "secret" not in payload and "rewrite" not in payload
        return list(payload.encode())

    calls = []

    def generate(batch, answer_tokens):
        calls.append(batch[0][1])
        if len(calls) == 2:
            raise RuntimeError("interrupt")
        return dict(answer="Fact", status="generated", output_tokens=1)

    model = SimpleNamespace(
        cfg=dict(top_k=1, answer_tokens=10),
        generate=generate,
        tokenizer=SimpleNamespace(apply_chat_template=render),
    )
    with pytest.raises(RuntimeError, match="interrupt"):
        answers.answer_stage(tmp_path, db, selected, model, print)
    answers.answer_stage(tmp_path, db, selected, model, print)
    assert calls == ["one", "two", "two"]
    records = list(rows(tmp_path / "answers.jsonl"))
    assert len(records) == 3
    assert records[0]["evidence"][0]["content"] == "Title\n\nFact"
    assert answers.summarize(tmp_path, tmp_path)["raw_query"] == {
        "generated": 2,
        "no_evidence": 1,
    }


def test_run_selection(tmp_path, monkeypatch):
    from src import common, experiment

    monkeypatch.setattr(common, "D", tmp_path)
    save(
        tmp_path / "dev.jsonl",
        [dict(query_id=str(i), tier="Self-repair") for i in range(4)],
        True,
    )
    monkeypatch.setattr(experiment, "validate", lambda: {"issues": {}})
    monkeypatch.setattr(experiment, "build", lambda: tmp_path)
    monkeypatch.setattr(experiment, "settings", lambda cfg: cfg)
    monkeypatch.setattr(experiment, "read", lambda p: {})
    for limit, size in [(None, 4), (2, 2), (10, 4)]:
        m, _, selected = experiment.plan("run", {}, ["raw_query"], limit)
        assert m["selected"] == [str(i) for i in range(size)]
        assert len(selected) == size
        assert m["tiers"] == ["Self-repair"]
