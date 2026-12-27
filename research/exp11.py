"""Construct controlled restoration paths, using a passage title as a proxy by default."""

from .common import corpus
from .extraction import extract
from .preprocessing import content
from .exp09 import FOLLOW, ACK


def build(data, annotations):
    targets = {}
    for src in sorted({x["source"] for x in data}):
        ids = {d for x in data if x["source"] == src for d in
               [*x["stale_passages"],*annotations.get(x["id"],{}).get("restore_gold",[])]}
        for d in corpus(src):
            if d["doc_id"] in ids:
                targets[src, d["doc_id"]] = d["title"]
    for x in data:
        p = extract(x["question"])
        if len(p.topics) != 1:
            continue
        a = annotations.get(x["id"])
        if a:
            target = a["restore_question"]
            gold = a["restore_gold"]
            if not gold or set(gold) & set(x["gold_passages"]) or any(
                (x["source"],d) not in targets for d in gold
            ):
                raise ValueError(x["id"])
        else:
            matches = [
                (d, targets[x["source"], d])
                for d in x["stale_passages"]
                if content(targets[x["source"], d]) & content(p.rejected)
            ]
            titles = {t for d, t in matches}
            if len(titles) != 1:
                continue
            target = "Tell me about " + next(iter(titles)) + "."
            gold = [d for d, t in matches]
        # The same initial target establishes the referent of indirect requests.
        for lag in [1, 3, 5, 10]:
            start = [dict(question=target, answer=ACK)]
            delay = [dict(question="Please answer the same request.", answer=ACK)] * (lag - 1)
            for arm, query in {
                "restore": "Actually, go back. " + target,
                "indirect": "Return to the topic I asked about just before my correction.",
                "continue": FOLLOW,
                "ordinary": "Actually, go back. " + target,
            }.items():
                initial = dict(
                    question=x["question"] if arm != "ordinary" else p.intended,
                    answer=ACK,
                )
                restored = arm != "continue"
                yield dict(
                    x,
                    history=x["history"] + start + [initial] + delay,
                    question=query,
                    tier=f"{arm}_{lag}",
                    gold_passages=gold if restored else x["gold_passages"],
                    stale_passages=(
                        x["gold_passages"] if restored else x["stale_passages"]
                    ),
                )


def variants(x):
    arm, lag = x["tier"].split("_")
    yield x["tier"], x["question"], x["history"], dict(
        arm=arm, lag=int(lag), synthetic=True
    )
