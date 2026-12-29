"""Additional within-benchmark development check for Exp 19, independent of k selection."""

from .sweep import *
from .preprocessing import clean, extract
from .common import benchmark

ROOT = Path("results/exp19/full/development")


def development():
    earlier = [x for sp in ["train", "test"] for x in benchmark(sp)]
    used = {
        (x["source"], d)
        for x in earlier
        for d in x["gold_passages"] + x["stale_passages"]
    }
    questions = {x["question"].strip().casefold() for x in earlier}
    groups = {x["conversation_id"] for x in earlier}
    for x in benchmark("dev"):
        if (
            x["tier"] != "Correction"
            or not x["stale_passages"]
            or not extract(x["question"]).topics
        ):
            continue
        if (
            x["conversation_id"] in groups
            or x["question"].strip().casefold() in questions
        ):
            continue
        if any(
            (x["source"], d) in used for d in x["gold_passages"] + x["stale_passages"]
        ):
            continue
        yield x


def run():
    freeze(ROOT, [__file__])
    data = list(development())
    assert len(data) == 250
    p = ROOT / "turn_scores.json"
    if not p.exists():
        model = selector()
        scores = {}
        for x in data:
            y = clean(x)
            scores[x["id"]] = model.score(
                extract(y["question"]).intended, turns(y["history"])
            ).tolist()
        save(p, scores)
        del model
    scores = read(p)
    for src in C["sources"]:
        plans = {}
        for x in data:
            if x["source"] != src:
                continue
            k = x["id"]
            forms = queries(clean(x), scores[k])
            plans[k] = {v: forms[v] for v in ["top2", "all", "recent2", "alone"]}
            plans[k]["intent_only"] = extract(x["question"]).intended
        search(ROOT, src, plans)
    save(ROOT / "done.json", dict(dev=len(data)))


if __name__ == "__main__":
    run()
