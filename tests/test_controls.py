import csv
import json
from types import SimpleNamespace

from src.gpu import vector
import pytest

from src import analysis, answers, experiment, inference, visualization
from src.common import METHODS, read, rows, save
from src.controls import CONDITIONS, identify
from src.retrieval import Index


def test_native_only(monkeypatch):
    monkeypatch.setattr(inference.torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(
        inference.torch.cuda,
        "is_bf16_supported",
        lambda including_emulation: including_emulation,
    )
    with pytest.raises(RuntimeError, match="Native BF16"):
        inference.require_gpu(dict(device="cuda:0", dtype="bfloat16"))


class FakeReader:
    def __init__(self, cfg):
        self.cfg = cfg
        self.tokenizer = self

    def apply_chat_template(self, messages, **kwargs):
        payload = messages[1]["content"]
        assert "secret" not in payload
        return list(payload.encode())

    def generate(self, batch, answer_tokens=None):
        if answer_tokens:
            data = json.loads(bytes(batch[0][0]))
            if "passages" in data:
                return dict(answer="ok", status="generated", output_tokens=1)
            groups = [
                dict(topic="old", turns=[t["index"]])
                for t in data["history"]
                if t["question"] == "old"
            ]
            return dict(answer=json.dumps(groups), status="generated")
        return [dict(query="new", fallback=None) for _ in batch]


@pytest.mark.parametrize("backend", ["local", "ida"])
def test_five_methods_and_controls(tmp_path, monkeypatch, backend):
    from src import api

    batches = []

    class Remote(FakeReader):
        def prefetch(self, requests, stage, log):
            assert requests
            batches.append(stage)

    monkeypatch.setattr(api, "Engine", Remote)
    for module in (analysis, answers):
        monkeypatch.setattr(module, "D", tmp_path)
    for name in ("R", "C"):
        monkeypatch.setattr(experiment, name, tmp_path)
    for name in ("validation_report", "dataset_statistics"):
        save(tmp_path / (name + ".json"), {})
    monkeypatch.setattr(visualization, "plots", lambda *a: None)
    monkeypatch.setattr(experiment, "doctor", lambda: {})
    monkeypatch.setattr(experiment, "Engine", FakeReader)
    idx = Index.__new__(Index)
    idx.ids = ["secret-old", "secret-new", "other"]
    idx.scores = lambda q: vector([10.0, 8.0, 0.0] if q != "old" else [10.0, 0.0, 0.0])
    assert idx.search("new", ["old"], 0) == idx.search("new")
    assert idx.search("new", ["old"])[0]["doc_id"] == "secret-new"
    monkeypatch.setattr(experiment, "Index", lambda _: idx)
    save(
        tmp_path / "corpus.jsonl",
        [dict(doc_id=i, title="title", section="", text="text") for i in idx.ids],
        True,
    )
    row = dict(
        query_id="q",
        conversation_id="c",
        tier="Correction",
        current_question="new",
        history=[dict(question=t, answer="a") for t in ["new", "old", "old"]],
        gold_ids=["secret-new"],
        stale_ids=["secret-old"],
    )
    save(tmp_path / "dev.jsonl", [row], True)
    cfg = dict(
        counterfactual=True,
        model="mock",
        backend=backend,
        batch_size=1,
        penalty=0.5,
        top_k=2,
        answer_tokens=10,
    )
    m = dict(mode="run", split="dev", model=cfg, methods=METHODS, selected=["q"])
    monkeypatch.setattr(experiment, "plan", lambda *a: (m, tmp_path, [row]))
    experiment.execute(SimpleNamespace(method=None, command="run", resume=None), cfg)
    assert batches == (
        ["original_rewrites", "variant_rewrites", "answers"] if backend == "ida" else []
    )
    run = next(tmp_path.glob("convrevise*"))
    assert (run / "COMPLETE").exists()
    for name, n in zip(("", *CONDITIONS), (3, 2, 2, 1, 0)):
        a = list(rows(run / name / "answers.jsonl"))
        assert len(a) == 5 and all(len(r["answer_history"]) == n for r in a)
        assert all(r["current_question"] == "new" for r in a)
    assert read(run / "drop_both" / "topics.json")["q"]["groups"] == []
    with (run / "counterfactual_pairs.csv").open() as f:
        assert len(list(csv.DictReader(f))) == 20


def test_invalid_extraction():
    model = FakeReader({})
    model.generate = lambda *a, **k: dict(
        answer='[{"topic":"x","turns":[9]}]', status="generated"
    )
    assert identify(dict(current_question="q", history=[]), model)["error"]
