"""Generate blinded independent review files locally and score completed annotations."""

import argparse, random, re
from collections import Counter
from statistics import mean
from .common import Path, benchmark, json, rows, save
from .extraction import extract
from .preprocessing import clean

DIR = Path("results/review_packet")
ACTIONS = ["suppress", "restore", "maintain", "clarify", "retain", "uncertain"]


def sample():
    strata = {}
    for x in benchmark("test"):
        if x["tier"] == "Correction":
            strata.setdefault(
                (x["source"], bool(extract(x["question"]).topics)), []
            ).append(x)
    rng = random.Random(42)
    data = []
    for key in sorted(strata):
        data += rng.sample(strata[key], 60)
    rng.shuffle(data)
    return data


def generate():
    DIR.mkdir(parents=True, exist_ok=True)
    for rater in ["A", "B"]:
        path = DIR / f"{rater}.jsonl"
        if path.exists():
            continue
        with path.open("x", encoding="utf8") as f:
            for x in sample():
                y = clean(x)
                line = dict(
                    id=y["id"],
                    history=y["history"],
                    question=y["question"],
                    action=None,
                    intended=None,
                    rejected=None,
                    useful=None,
                    obsolete=None,
                    notes="",
                )
                f.write(json.dumps(line, ensure_ascii=False) + "\n")


def validate(path, data):
    out = {}
    for r in rows(path):
        k = r["id"]
        if k in out or k not in data or r["action"] not in ACTIONS:
            raise ValueError(f"Incomplete, duplicate or invalid row {k}")
        y = clean(data[k])
        if y["question"] != r["question"] or y["history"] != r["history"]:
            raise ValueError(k)
        for field in ["intended", "rejected"]:
            if not isinstance(r[field], list) or any(
                not a.strip() or a not in y["question"] for a in r[field]
            ):
                raise ValueError((k, field))
        for field in ["useful", "obsolete"]:
            if not isinstance(r[field], list) or any(
                type(a) != int or not 1 <= a <= len(y["history"]) for a in r[field]
            ):
                raise ValueError((k, field))
        out[k] = r
    if out.keys() != data.keys():
        raise ValueError("Review packet incomplete")
    return out


def f1(a, b):
    a, b = Counter(a), Counter(b)
    return (
        2 * sum((a & b).values()) / (sum(a.values()) + sum(b.values()))
        if a or b
        else 1.0
    )


def tokens(parts):
    return re.findall(r"\w+", " ".join(parts).casefold())


def score():
    data = {x["id"]: x for x in sample()}
    a, b = [validate(DIR / f"{r}.jsonl", data) for r in "AB"]
    acc = mean(a[k]["action"] == b[k]["action"] for k in data)
    expected = sum(
        mean(a[k]["action"] == v for k in data)
        * mean(b[k]["action"] == v for k in data)
        for v in ACTIONS
    )
    result = dict(
        n=len(data),
        agreement=acc,
        kappa=(acc - expected) / (1 - expected) if expected < 1 else None,
    )
    for field in ["intended", "rejected", "useful", "obsolete"]:
        fn = tokens if field in ["intended", "rejected"] else set
        result[field + "_f1"] = mean(f1(fn(a[k][field]), fn(b[k][field])) for k in data)
    save(DIR / "agreement.json", result)
    if (DIR / "adjudicated.jsonl").exists():
        gold = validate(DIR / "adjudicated.jsonl", data)
        for eligible in [True, False]:
            keys = [
                k for k in data if bool(extract(data[k]["question"]).topics) == eligible
            ]
            parsed = {k: extract(data[k]["question"]) for k in keys}
            save(
                DIR / f"parser_{eligible}.json",
                dict(
                    n=len(keys),
                    rejection_f1=mean(
                        f1(tokens(parsed[k].topics), tokens(gold[k]["rejected"]))
                        for k in keys
                    ),
                    intended_f1=mean(
                        f1(tokens([parsed[k].intended]), tokens(gold[k]["intended"]))
                        for k in keys
                    ),
                    actions=dict(Counter(gold[k]["action"] for k in keys)),
                ),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", action="store_true")
    score() if parser.parse_args().score else generate()
