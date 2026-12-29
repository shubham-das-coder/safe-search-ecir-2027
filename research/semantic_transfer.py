"""Test how automatic span selection affects ranking on the external probe."""

import shutil
from .sweep import freeze, read, selector, turns, context, select, search, save, digest
from .exp19 import ROOT as BANKROOT, bank
from .exp20 import ROOT as SEMROOT

ROOT = SEMROOT / "external"


def run():
    matrices = [BANKROOT / "banking77" / (m + "_docs.npy") for m in ["e5", "bge"]]
    freeze(
        ROOT,
        [
            __file__,
            BANKROOT / "cases.json",
            BANKROOT / "scores.json",
            SEMROOT / "predictions.json",
            *matrices,
        ],
    )
    preds = read(SEMROOT / "predictions.json")
    docs, cases = bank()
    assert cases == read(BANKROOT / "cases.json")
    model = selector()
    scores = read(BANKROOT / "scores.json")
    plans = {}
    for x in cases:
        k = x["id"]
        h = x["history"]
        q = x["question"]
        plans[k] = {}
        for arm, p in preds[k].items():
            t = p["intended"]
            if t not in scores[k]:
                scores[k][t] = model.score(t, turns(h)).tolist()
            plans[k][arm] = (
                context(q, select(h, scores[k][t], 2))
                if p["accepted"]
                else context(q, h)
            )
        plans[k]["augmented_raw_fallback"] = (
            plans[k]["augmented"]
            if preds[k]["augmented"]["accepted"]
            else context(q, select(h, scores[k][q], 2))
        )
    del model
    save(ROOT / "scores.json", scores)
    # Both experiments search the same 10,003 utterances in the same order.
    for source in matrices:
        path = ROOT / "banking77" / source.name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            tmp = path.with_suffix(".tmp")
            shutil.copyfile(source, tmp)
            tmp.replace(path)
        assert digest(path) == digest(source)
    search(ROOT, "banking77", plans, docs)
    save(ROOT / "done.json", dict(n=len(cases)))


if __name__ == "__main__":
    run()
