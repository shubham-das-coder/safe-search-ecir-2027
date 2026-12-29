"""Learned turn budgets using the frozen positive span, no parameter fitting."""

from .sweep import *
from .exp17 import population, ROOT as BASE
from .preprocessing import clean, extract

ROOT = Path("results/exp18/full")


def run():
    freeze(ROOT, [__file__])
    data = list(population())
    assert len(data) == 521
    scorefile = ROOT / "turn_scores.json"
    if not scorefile.exists():
        model = selector()
        logits = {}
        for i, (_, x) in enumerate(data):
            y = clean(x)
            logits[x["id"]] = model.score(
                extract(y["question"]).intended, turns(y["history"])
            ).tolist()
            if i % 100 == 0:
                print("scored", i, flush=True)
        save(scorefile, logits)
        del model
    scores = read(scorefile)
    for src in C["sources"]:
        plans = {}
        for split in ["test", "train"]:
            old = read(BASE / split / src / "queries.json")
            for sp, x in data:
                if sp != split or x["source"] != src:
                    continue
                k = x["id"]
                plans[k] = queries(clean(x), scores[k])
                assert (
                    plans[k]["top2"] == old[k]["ce_top2"]
                    and plans[k]["all"] == old[k]["full"]
                )
        search(ROOT, src, plans)
    save(ROOT / "done.json", dict(test=448, replication=73))


if __name__ == "__main__":
    run()
