from .common import C, D, R, read, rows, save
from .download import DATA, REV, fetch, sha

EXPECTED = dict(train=839, dev=431, test=3500, corpus=434179)
PROOF = R / "dataset_manifest.json"


def hashes():
    return {s: sha(D / (s + ".jsonl")) for s in EXPECTED}


def convert(r, s):
    fields = dict(
        source="dataset",
        id="query_id",
        conversation_id="conversation_id",
        eval_set="eval_set",
        tier="tier",
        question="current_question",
        gold_passages="gold_ids",
        stale_passages="stale_ids",
    )
    h = [
        {("turn_id" if k == "turn" else k): v for k, v in t.items()}
        for t in r["history"]
    ]
    return dict(
        split=s,
        history=h,
        metadata={k: v for k, v in r.items() if k not in fields and k != "history"},
        **{v: r[k] for k, v in fields.items()},
    )


def prepare():
    if PROOF.exists() and D.exists():
        if read(PROOF) != dict(revision=REV, files=hashes()):
            raise ValueError("dataset drift")
        return
    staging = C / "staging"
    files = ["benchmark/" + s + ".jsonl" for s in ("train", "dev", "test")] + [
        "corpus/topiocqa.jsonl"
    ]
    fetch(DATA, REV, files, staging)
    install_verified(staging)


def install_verified(staging):
    D.mkdir(exist_ok=True)
    for s in ("train", "dev", "test"):
        save(
            D / (s + ".jsonl"),
            (
                convert(r, s)
                for r in rows(staging / (s + ".jsonl"))
                if r["source"] == "topiocqa" and r["eval_set"] == s + "_topiocqa"
            ),
            True,
        )
    (staging / "topiocqa.jsonl").replace(D / "corpus.jsonl")
    save(PROOF, dict(revision=REV, files=hashes()))
    for s in ("train", "dev", "test"):
        (staging / (s + ".jsonl")).unlink()


if __name__ == "__main__":
    prepare()
