from types import SimpleNamespace
import pytest
from src import experiment as exp
from src.common import rows, METHODS, read, save


def test_resume_and_no_overwrite(tmp_path, monkeypatch):
    r = tmp_path
    for name in ("validation_report", "dataset_statistics"):
        save(r / (name + ".json"), {})
    for k in ("C", "R"):
        monkeypatch.setattr(exp, k, r)
    monkeypatch.setattr(exp, "answer_stage", lambda *a: None)
    monkeypatch.setattr(exp, "doctor", lambda: {})
    selected = [
        dict(query_id=str(i), current_question="q" + str(i), history=[])
        for i in range(3)
    ]
    m = dict(split="dev", mode="smoke", model={}, methods=["full_history"])
    monkeypatch.setattr(exp, "plan", lambda *a: (m, r, selected))
    monkeypatch.setattr(exp, "analyze", lambda *a: None)
    monkeypatch.setattr(exp, "prompts", lambda row, *a: ([int(row["query_id"])], 0))
    calls = []

    class Model:
        def __init__(self, cfg):
            self.tokenizer = None
            self.cfg = cfg

        def generate(self, batch):
            calls.extend(q for _, q in batch)
            return [dict(query=q, fallback=None) for _, q in batch]

    class Index:
        def __init__(self, p):
            pass

        def search(self, q):
            if q == "q1" and self.fail:
                Index.fail = False
                raise KeyboardInterrupt
            return []

        fail = True

    monkeypatch.setattr(exp, "Index", Index)
    monkeypatch.setattr(exp, "Engine", Model)
    args = SimpleNamespace(command="smoke", method="full_history", resume=None)
    cfg = dict(model="test", batch_size=2)
    with pytest.raises(KeyboardInterrupt):
        exp.execute(args, cfg)
    args.resume = next(r.glob("convrevise*"))
    exp.execute(args, cfg)
    assert calls == ["q0", "q1", "q2"]
    assert len(list(rows(args.resume / "generated_queries.jsonl"))) == 3
    with pytest.raises(ValueError):
        exp.execute(args, cfg)


def test_pilot_gate(tmp_path, monkeypatch):
    monkeypatch.setattr(exp, "R", tmp_path)
    plan = dict(
        mode="pilot",
        methods=METHODS,
        model={},
        dataset={},
        retrieval={},
        source={},
        seed=42,
        bootstrap=2000,
        tiers=[],
        preprocessing="test",
    )
    save(tmp_path / "manifest.json", plan)
    (tmp_path / "COMPLETE").touch()
    monkeypatch.setattr(exp, "plan", lambda *a: ({**plan, "mode": "full"}, None, None))
    with pytest.raises(ValueError):
        exp.freeze({}, tmp_path, False)
    exp.freeze({}, tmp_path, True)
    frozen = next(tmp_path.glob("freeze*"))
    assert read(frozen)["reviewed"]
    with pytest.raises(FileExistsError):
        exp.freeze({}, tmp_path, True)
    args = SimpleNamespace(command="full", method=None, frozen=frozen)
    plan["seed"] = 43
    with pytest.raises(ValueError, match="freeze mismatch"):
        exp.execute(args, {})
