"""Opt-in offline integration test with real turns, evidence and pretrained models."""
import argparse
import os

import pytest

import rag
from common import DATA, rows, write
from evaluation.study import load_run, summarize


@pytest.mark.skipif(os.getenv("CHECK_MODELS") != "1", reason="Set CHECK_MODELS=1 with local models")
@pytest.mark.parametrize("dataset,split", [("qrecc","test"), ("topiocqa","validation")])
def test_local_models(tmp_path, monkeypatch, dataset, split):
    # Keep test indexes and outputs isolated from research runs.
    source = DATA/dataset/(split+".jsonl")
    passages = {r["doc_id"]:r for r in rows(DATA/dataset/"passages_preview.jsonl")}
    turn = next(r for r in rows(source) if r["history_size"]>=10 and r["scorable"]
                and set(r["relevant_ids"]) <= passages.keys())
    ids = set(list(passages)[:10]) | set(turn["relevant_ids"])
    write(tmp_path/dataset/"passages_preview.jsonl", (passages[i] for i in sorted(ids)))
    write(tmp_path/dataset/source.name, [turn])
    monkeypatch.setattr(rag, "DATA", tmp_path)
    monkeypatch.setattr(rag, "RESULTS", tmp_path/"results")
    monkeypatch.setattr(rag, "INDICES", tmp_path/"indices")
    for model in ("bm25","e5small","e5base","rrf"):
        args = argparse.Namespace(dataset=dataset, preview=True, model=model, modes=rag.STUDY_MODES,
            threshold=rag.DEFAULT_THRESHOLD, qid=None, limit=None, top_k=2, llm=rag.LLM, retrieval_only=model!="rrf")
        path = rag.evaluate(args)
        records = load_run(path, source, rag.STUDY_MODES)
        tables = summarize(records, (), draws=50)
        assert len(records)==1 and tables["windows"]
        assert any(r["metric"]=="token_f1" for r in tables["overview"]) == (model=="rrf")
        assert all(len(r["hits"]) for r in rows(path))
