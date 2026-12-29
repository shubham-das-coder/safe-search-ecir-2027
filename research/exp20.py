"""Frozen clause candidates + MiniLM entailment scoring. No gold in extraction."""

from collections import defaultdict
import re
from .sweep import *
from .preprocessing import clean
from .extraction import extract
from .fetch_transfer import MODEL, SHA, BANK
from .common import benchmark
from .exp19 import bank

ROOT = Path("results/exp20/full")
# Candidate segmentation is shared by the positional baseline and NLI classifier.
SPLIT = re.compile(
    r"(?<=[.!?;])\s+|\s+[—–]\s+|,\s+(?=(?:but |i |it.s |what |which |not |back |the |could |can |tell ))|\s+(?=(?:i mean[t]? |i want(?:ed)? |rather than |instead of ))",
    re.I,
)
CUE = re.compile(
    r"^(?:(?:no|uh|okay|sorry|actually|wait|please|hold on|oops|but|well)[,!. ]+)*(?:(?:i (?:was |am )?(?:not |never )?asking (?:about |for )?|i (?:didn.t |don.t )?(?:mean[t]?|want(?:ed)?) |i.m asking about |not |rather than |instead of |ignore |forget (?:about )?|disregard |back to |wrong (?:one|person)[., ]+))?",
    re.I,
)
NEG = re.compile(
    r"\b(?:not|wrong|never|no|neither|don.t|wasn.t|didn.t|isn.t|disregard|forget|ignore|instead of|rather than|mistake|mixed|mixing)\b",
    re.I,
)


def strip_cue(s):
    t = CUE.sub("", s.strip(), count=1)
    if ":" in t and NEG.search(t.split(":")[0]) and len(t.split(":")[0].split()) <= 7:
        t = t.split(":", 1)[1]
    return t.strip(" ,.!?;:—–")


def candidates(q):
    if not NEG.search(q):
        return []
    spans = []
    for m in SPLIT.finditer(q):
        a, b = strip_cue(q[: m.start()]), strip_cue(q[m.end() :])
        if not a or not b or a.casefold() == b.casefold():
            continue
        if (
            min(len(a.split()), len(b.split())) < 1
            or max(len(a.split()), len(b.split())) < 2
        ):
            continue
        spans.append((a, b))
    return list(dict.fromkeys(spans))


def choose(q, pairs, values, threshold=0.15):
    if not pairs:
        return dict(intended=q, rejected=[], accepted=False, margin=None)
    a, b = max(pairs, key=lambda pair: abs(values[pair[0]] - values[pair[1]]))
    margin = values[b] - values[a]
    if margin < 0:
        a, b = b, a
    accept = abs(margin) >= threshold and len(b.split()) >= 2
    return dict(
        intended=b if accept else q,
        rejected=[a] if accept else [],
        accepted=accept,
        margin=abs(margin),
        candidate_target=b,
        candidate_rejection=a,
    )


def infer(dataset):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    assert digest(MODEL / "model.safetensors") == SHA
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
    model = (
        AutoModelForSequenceClassification.from_pretrained(MODEL, local_files_only=True)
        .eval()
        .to(device)
    )
    labels = model.config.label2id
    jobs = []
    out = {}
    for k, q in dataset.items():
        pairs = candidates(q)
        vals = dict.fromkeys(t for pair in pairs for t in pair)
        out[k] = dict(pairs=pairs, values=vals)
        jobs.extend((k, q, t) for t in vals)
    jobs.sort(key=lambda r: len(r[1]) + len(r[2]))
    with torch.inference_mode():
        for i in range(0, len(jobs), 8):
            batch = jobs[i : i + 8]
            tokens = tok(
                ["The customer says: " + q for k, q, t in batch],
                ["The customer is asking about " + t + "." for k, q, t in batch],
                padding=True,
                truncation=True,
                max_length=384,
                return_tensors="pt",
            ).to(device)
            probs = model(**tokens).logits.float().softmax(-1)
            v = probs[:, labels["entailment"]] - probs[:, labels["contradiction"]]
            for (k, q, t), score in zip(batch, v.cpu().tolist()):
                out[k]["values"][t] = score
            if i % 800 == 0:
                print("NLI", i, len(jobs), flush=True)
    return out


def methods(q, record):
    p = extract(q)
    rule = dict(intended=p.intended, rejected=list(p.topics), accepted=bool(p.topics))
    semantic = choose(q, record["pairs"], record["values"])
    eligible = [(a, b) for a, b in record["pairs"] if len(b.split()) >= 2]
    position = (
        dict(intended=eligible[0][1], rejected=[eligible[0][0]], accepted=True)
        if eligible
        else dict(intended=q, rejected=[], accepted=False)
    )
    return dict(
        rule=rule,
        position=position,
        semantic=semantic,
        augmented=rule if rule["accepted"] else semantic,
    )


def run():
    freeze(
        ROOT,
        [
            __file__,
            "research/exp19.py",
            "research/fetch_transfer.py",
            BANK / "train.csv",
            BANK / "test.csv",
            MODEL / "checksums.json",
        ],
    )
    _, external = bank()
    data = [clean(x) for x in benchmark("test") if x["tier"] == "Correction"]
    natural = [x for x in benchmark("train") if x["tier"] == "Natural"]
    dataset = {x["id"]: x["question"] for x in data + external + natural}
    assert len(dataset) == len(data) + len(external) + len(natural)
    path = ROOT / "nli.json"
    if not path.exists():
        save(path, infer(dataset))
    rec = read(path)
    predictions = {k: methods(q, rec[k]) for k, q in dataset.items()}
    save(ROOT / "predictions.json", predictions)
    path = ROOT / "selector.json"
    if not path.exists():
        model = selector()
        scores = {}
        for i, x in enumerate(data):
            k = x["id"]
            requests = {
                r["intended"] for r in predictions[k].values() if r["accepted"]
            } | {x["question"]}
            scores[k] = {
                t: model.score(t, turns(x["history"])).tolist()
                for t in sorted(requests)
            }
            if i % 100 == 0:
                print("selection", i, flush=True)
        save(path, scores)
        del model
    scores = read(path)
    for src in C["sources"]:
        plans = {}
        for x in data:
            if x["source"] != src:
                continue
            k = x["id"]
            q = x["question"]
            h = x["history"]

            def selected(t):
                return context(q, select(h, scores[k][t], 2))

            form = {"raw_top2": selected(q)}
            for arm, r in predictions[k].items():
                if r["accepted"]:
                    form[arm] = selected(r["intended"])
            plans[k] = form
        search(ROOT, src, plans)
    save(
        ROOT / "done.json",
        dict(test=len(data), external=len(external), natural=len(natural)),
    )


if __name__ == "__main__":
    run()
