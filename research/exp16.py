"""Selective, reversible correction handling. Decisions use only user-visible text."""

import json
import re
from time import perf_counter
import numpy as np
from .common import Path, corpus, passage, save
from .preprocessing import clean, context, state, returns
from .extraction import extract
from .retrieval import Search, norm, rank
from .reranking import rerank, react
from .evaluation import metrics


def decide(q, h, ablation="selective"):
    if ablation == "no_history":
        h = []
    p = extract(q)
    prior, active = state(h, q)
    restored = [t for t in prior if returns(t, q)]
    if ablation == "no_restore":
        active = list(prior)
    ambiguous = bool(
        re.search(
            r"^(no[,! ]+)?(the )?(other one|other person|different one)[.!? ]*$",
            q,
            re.I,
        )
    )
    if ambiguous and ablation != "no_clarify":
        return "clarify", q, [], 0.0
    if active and ablation != "no_restore" and re.search(
        r"\b(go back|return) to (the )?(earlier|previous|first|original|topic .*before)",q,re.I
    ):
        latest=max(prior[t] for t in active)
        candidates=[t for t in active if prior[t]==latest]
        if len(candidates)==1:
            target=candidates[0]
            return "restore",target+" "+q,[t for t in active if t!=target],0.7
        if ablation!="no_clarify":
            return "clarify",q,[],0.
    if restored and ablation != "no_restore" and not p.topics:
        return "restore", q, active, 0.7
    if p.topics:
        return "suppress", p.intended, list(dict.fromkeys([*p.topics,*active])), 1.0
    if active:
        return "maintain", q, active, 0.7
    return "retain", q, [], 0.0


def selective(engine, q, h, weight, arm):
    action, intent, topics, confidence = decide(q, h, arm)
    if action == "clarify":
        return [], [], dict(action=action, prompt="Which topic did you mean?")
    history = [] if arm == "no_history" else h
    if action == "restore":
        history = []
    if arm == "unconditional":
        topics = list(dict.fromkeys([*topics,*state(h, q)[0]]))
        confidence = 1.0
    idx, raw = engine.search(context(intent, history))
    if not topics:
        return idx, raw, dict(action=action)
    risk = np.maximum.reduce([norm(engine.local(t, idx)) for t in topics])
    if arm != "no_protection" and action == "suppress":
        risk *= 1 - norm(engine.local(intent, idx))
    if arm == "no_confidence":
        confidence = 1.0
    z = norm(raw) - weight * confidence * risk
    order = rank(z)
    return (
        idx[order],
        z[order],
        dict(action=action, topics=topics, confidence=confidence),
    )


class CrossEncoder:
    def __init__(self, path, device):
        from transformers import AutoTokenizer, AutoModelForSequenceClassification

        self.tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = (
            AutoModelForSequenceClassification.from_pretrained(
                path, local_files_only=True
            )
            .eval()
            .to(device)
        )

    def score(self, query, docs):
        import torch

        scores = []
        with torch.inference_mode():
            for i in range(0, len(docs), 4):
                part = docs[i : i + 4]
                inputs = self.tok(
                    [query] * len(part),
                    part,
                    truncation=True,
                    max_length=512,
                    padding=True,
                    return_tensors="pt",
                )
                logits = self.model(**inputs.to(self.model.device)).logits
                values = logits[:, 0] if logits.shape[1]==1 else logits.softmax(-1)[:, -1]
                scores.extend(values.float().cpu().tolist())
        return np.asarray(scores)


def methods(engine, q, h, w, cross, texts):
    yield from rerank(engine, q, h, w)
    for name, idx, s, meta in react(engine, q, h, context(q, h), w):
        if name != "original":
            yield name, idx, s, meta
    for key, u in [
        ("removal_end", context(extract(q).intended, h)),
        ("rewrite", extract(q).intended),
    ]:
        yield key, *engine.search(u), {}
    for arm in (
        "selective",
        "no_history",
        "no_restore",
        "no_confidence",
        "unconditional",
        "no_clarify",
        "no_protection",
    ):
        yield arm, *selective(engine, q, h, w, arm)
    if cross:
        idx, _ = engine.search(context(q, h))
        z = cross.score(extract(q).intended, [texts[i] for i in idx])
        order = rank(z)
        yield "cross_encoder", idx[order], z[order], {}


def run(data, root, systems, sources, device, cross_path=None):
    cross = CrossEncoder(cross_path, device) if cross_path else None
    for src in sources:
        part = [x for x in data if x["source"] == src]
        if not part:
            continue
        texts = [passage(d) for d in corpus(src)] if cross else None
        for system in systems:
            engine = Search(src, system)
            dest = root / system / src
            dest.mkdir(parents=True, exist_ok=True)
            weight = json.loads(
                (Path("results/frozen") / system / (src + ".json")).read_text()
            )["weight"]
            count = 0
            try:
                if engine.enc and device == "cuda" and engine.enc.device != "cuda":
                    raise RuntimeError("CUDA required")
                tmp = dest / "runs.tmp"
                with tmp.open("w", encoding="utf8") as f:
                    for x in part:
                        y = clean(x)
                        tic = perf_counter()
                        for name, idx, s, meta in methods(
                            engine, y["question"], y["history"], weight, cross, texts
                        ):
                            ms = 1000 * (perf_counter() - tic)
                            ids = [engine.ids[i] for i in idx]
                            m = metrics(ids, x)
                            if name == "original":
                                baseline = m["hit10"]
                            clarified = meta.get("action") == "clarify"
                            m.update(
                                clarified=int(clarified),
                                latency_ms=ms,
                                lost_hit=(
                                    int(not m["hit10"])
                                    if baseline and not clarified
                                    else None
                                ),
                                success=(
                                    int(m["hit10"] and not m["stale_hit10"])
                                    if m["annotated"]
                                    else None
                                ),
                                correct_action=(
                                    int(meta.get("action") == x["expected_action"])
                                    if "expected_action" in x and "action" in meta
                                    else None
                                ),
                            )
                            r = dict(
                                id=x["id"],
                                conversation=x["conversation_id"],
                                system=system,
                                source=src,
                                variant=name,
                                ids=ids,
                                scores=list(map(float, s)),
                                meta=meta,
                                metrics=m,
                            )
                            f.write(
                                json.dumps(r, ensure_ascii=False, allow_nan=False)
                                + "\n"
                            )
                            count += 1
                            tic = perf_counter()
                tmp.replace(dest / "runs.jsonl")
                save(
                    dest / "done.json",
                    dict(n=count, cross_encoder=cross_path, weight=weight),
                )
            finally:
                engine.close()
