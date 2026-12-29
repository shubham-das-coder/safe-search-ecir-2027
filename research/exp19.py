"""External controlled transfer using BANKING77 utterances and intent judgments."""

import csv, random
from collections import defaultdict
from .sweep import *
from .fetch_transfer import BANK
from .extraction import extract

ROOT = Path("results/exp19/full")


def bank():
    def load(split):
        with open(BANK / (split + ".csv"), encoding="utf8") as f:
            return list(csv.DictReader(f))

    train = load("train")
    test = load("test")
    assert (len(train), len(test)) == (10003, 3080)
    key = lambda s: " ".join(s.casefold().split())
    seen = {key(r["text"]) for r in train}
    phrases = defaultdict(list)
    docs = defaultdict(list)
    for i, r in enumerate(train):
        docs[r["category"]].append(i)
    for row in test:
        q = row["text"].strip()
        if key(q) not in seen:
            phrases[row["category"]].append(q)
        seen.add(key(q))
    rng = random.Random(42)
    labels = sorted(phrases)
    assert len(labels) == 77 and min(map(len, phrases.values())) >= 32
    for label in labels:
        rng.shuffle(phrases[label])
    cases = []
    for j in range(4):
        rng.shuffle(labels)
        for i, label in enumerate(labels):
            wrong = labels[(i + 1) % 77]
            get = lambda n: phrases[labels[(i + n) % 77]].pop()
            target = get(0)
            reject = get(1).rstrip(" .!?")
            history = [get(n) for n in [0, 1, 1, 2, 3, 4]]
            rng.shuffle(history)
            pre = [
                "Not ",
                "I was not asking about ",
                "That was the wrong request: ",
                "Please disregard ",
            ][j]
            question = pre + reject + ". " + target
            cases.append(
                dict(
                    id=f"bank_{j}_{i}",
                    source="banking77",
                    conversation_id=label,
                    question=question,
                    history=[[q, "Understood."] for q in history],
                    template=j,
                    intended=target,
                    rejected=[reject],
                    stale_class=wrong,
                    gold_passages=docs[label],
                    stale_passages=docs[wrong],
                )
            )
    return [r["text"] for r in train], cases


def run():
    freeze(
        ROOT,
        [__file__, "research/fetch_transfer.py", BANK / "test.csv", BANK / "train.csv"],
    )
    docs, data = bank()
    save(ROOT / "cases.json", data)
    path = ROOT / "scores.json"
    if not path.exists():
        model = selector()
        scores = {}
        for i, x in enumerate(data):
            q = x["question"]
            h = turns(x["history"])
            p = extract(q)
            scores[x["id"]] = {
                s: model.score(s, h).tolist()
                for s in sorted({p.intended, q, x["intended"]})
            }
            if i % 50 == 0:
                print("external selection", i, flush=True)
        save(path, scores)
        del model
    scores = read(path)
    plans = {}
    for x in data:
        k = x["id"]
        q = x["question"]
        p = extract(q)
        h = x["history"]
        plan = queries(x, scores[k][p.intended])
        plan.update(
            intent_only=p.intended,
            raw_top2=context(q, select(h, scores[k][q], 2)),
            oracle_top2=context(q, select(h, scores[k][x["intended"]], 2)),
            oracle_alone=x["intended"],
            rule_policy=plan["top2"] if p.topics else plan["all"],
        )
        plans[k] = plan
    search(ROOT, "banking77", plans, docs)
    save(ROOT / "done.json", dict(n=len(data), intents=77, corpus=len(docs)))


if __name__ == "__main__":
    run()
