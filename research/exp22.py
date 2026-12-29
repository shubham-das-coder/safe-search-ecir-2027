"""MANtIS human negative feedback, observed next response retrieval."""

import subprocess, requests
from .exp21 import *

DATA = Path("data/mantis")
KEY = "1JI9VAuHllyZxr7XhTYLhx7iI2EVd3-a4"
ARCHIVE = DATA / KEY
SHA = "7863b9e4d4b49713d62bbc821f8653dc2be450b3f9f121e60e2596b1ececf424"


def fetch():
    DATA.mkdir(exist_ok=True, parents=True)
    if not ARCHIVE.exists():
        r = requests.get(
            "https://drive.usercontent.google.com/download?id="
            + KEY
            + "&export=download&confirm=t",
            timeout=180,
        )
        r.raise_for_status()
        tmp = ARCHIVE.with_suffix(".part")
        tmp.write_bytes(r.content)
        assert digest(tmp) == SHA
        tmp.replace(ARCHIVE)
    assert digest(ARCHIVE) == SHA
    subprocess.run(
        [
            "tar",
            "-xf",
            str(ARCHIVE),
            "-C",
            str(DATA),
            *["merged_" + s + "_intents.json" for s in ("train", "dev", "test")],
        ],
        check=True,
    )


def key(t):
    return " ".join(re.findall(r"\w+", t.casefold()))


def prepare(split, seen):
    docs = {}
    cases = {}
    skipped = 0
    for k, x in read(DATA / f"merged_{split}_intents.json").items():
        u = x["utterances"]
        if not u or "intent" not in u[0]:
            continue
        t = [a["utterance"].strip() for a in u]
        tags = {
            ("post", x["category"], str(u[0]["id"])),
            ("initial", key(t[0])),
            ("title", key(x["title"])),
        }
        tags.update(("text", key(a)) for a in t if len(key(a)) >= 45)
        overlap = bool(tags & seen)
        seen.update(tags)
        if overlap:
            skipped += 1
            continue
        cid = f"mantis_{split}_{k}"
        for j in range(3, len(u)):
            if u[j]["actor_type"] != "agent" or not t[j]:
                continue
            doc = docs.setdefault(t[j], len(docs))
            if cid in cases or "NF" not in u[j - 1].get("intent", []):
                continue
            if any(
                a["actor_type"] != ("agent" if i % 2 else "user")
                for i, a in enumerate(u[: j + 1])
            ) or key(t[j]) in map(key, t[:j]):
                continue
            cases[cid] = dict(
                id=cid,
                conversation_id=cid,
                source="mantis",
                tier="NF",
                question=t[j - 1],
                history=[
                    dict(question=t[i], answer=t[i + 1]) for i in range(0, j - 1, 2)
                ],
                gold_passages=[doc],
                stale_passages=None,
                domain=x["category"],
            )
    return list(docs), cases, skipped


def external(i, split, seen):
    path = Path(f"results/exp{i}/full")
    docs, xs, skipped = prepare(split, seen)
    print(split, len(docs), len(xs), skipped, flush=True)
    assert len(docs) >= 100 and xs
    guard(path / "population", dict(cases=xs, docs=docs, excluded=skipped))
    p = path / "turn_scores.json"
    if not p.exists():
        model = selector()
        scores = {}
        times = {}
        for k, x in xs.items():
            y = clean(x)
            start = time.perf_counter()
            scores[k] = model.score(
                extract(y["question"]).intended, turns(y["history"])
            ).tolist()
            times[k] = 1000 * (time.perf_counter() - start)
        save(path / "selector_ms.json", times)
        save(p, scores)
        del model
    scores = read(p)
    plans = {k: queries(clean(x), scores[k]) for k, x in xs.items()}
    start = time.perf_counter()
    fresh = not (path / "mantis/bm25.npy").exists()
    search(path, "mantis", plans, docs)
    if fresh:
        save(
            path / "time.json",
            dict(
                seconds=time.perf_counter() - start,
                strings=len(set(q for g in plans.values() for q in g.values())),
            ),
        )
    save(path / "done.json", dict(n=len(xs), corpus=len(docs)))
