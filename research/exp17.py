"""Full-corpus controlled history selection. No tuning on new results."""

import hashlib
import random
import numpy as np
from .common import C, Path, benchmark, corpus, digest, json, save
from .preprocessing import clean, context, content, turns
from .extraction import extract
from .retrieval import Search, Encoder, directory, norm, rank, top, fuse, local_rrf
from .evaluation import metrics
from .exp16 import CrossEncoder

ROOT = Path("results/exp17")
CE = "models/cross-encoder/ms-marco-MiniLM-L-6-v2"


def population():
    seen = set()
    questions, conversations = set(), set()
    for split in ["dev", "test"]:
        for x in benchmark(split):
            seen.update(
                (x["source"], d) for d in x["gold_passages"] + x["stale_passages"]
            )
            questions.add(x["question"].casefold().strip())
            conversations.add(x["conversation_id"])
    for split in ["train", "test"]:
        for x in benchmark(split):
            if (
                x["tier"] != "Correction"
                or not x["stale_passages"]
                or not extract(x["question"]).topics
            ):
                continue
            if split == "train" and (
                x["conversation_id"] in conversations
                or x["question"].casefold().strip() in questions
                or any(
                    (x["source"], d) in seen
                    for d in x["gold_passages"] + x["stale_passages"]
                )
            ):
                continue
            yield split, x


def forms(x, scores):
    h, q = x["history"], x["question"]
    p = extract(q)
    terms = content(p.rejected) - content(p.intended)
    drop = {i for i, t in enumerate(turns(h)) if terms & content(t)}
    keep = lambda skip: [t for i, t in enumerate(h) if i not in skip]
    rng = random.Random("42/" + x["id"])
    random_drop = set(rng.sample(range(len(h)), len(drop)))
    # Nearest unused alternative turns, same number if feasible.
    available = set(range(len(h))) - drop
    near = set()
    for i in sorted(drop):
        if not available:
            break
        j = min(available, key=lambda j: (abs(j - i), j))
        near.add(j)
        available.remove(j)
    best = set(rank(scores)[:2])
    result = dict(
        full=context(q, h),
        none=q,
        rewrite=p.intended,
        user=context(q, [[u, ""] for u, a in h]),
        random=context(q, keep(random_drop)),
        cleaned=context(q, keep(drop)),
        recent=context(q, h[-2:]),
        ce_top2=context(q, [t for i, t in enumerate(h) if i in best]),
        cleaned_intent=context(p.intended, keep(drop)),
        intent_history=context(p.intended, h),
    )
    if len(near) == len(drop):
        result["nearby"] = context(q, keep(near))
    return result


def protected(raw, intent, topics, weight):
    risk = np.maximum.reduce([norm(a) for a in topics])
    return rank(norm(raw) - weight * risk * (1 - norm(intent)))


def prepare():
    import torch

    torch.set_num_threads(4)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    ce = CrossEncoder(CE, device)
    for split in ["train", "test"]:
        for src in C["sources"]:
            folder = ROOT / split / src
            if (folder / "queries.json").exists():
                continue
            out = {}
            for sp, item in POP:
                if sp != split or item["source"] != src:
                    continue
                x = clean(item)
                p = extract(x["question"])
                scores = ce.score(p.intended, turns(x["history"]))
                out[x["id"]] = forms(x, scores)
            save(folder / "queries.json", out)
            print("turn selector", split, src, len(out), flush=True)


def run(src):
    import torch, bm25s

    ids = [x["doc_id"] for x in corpus(src)]
    lex = bm25s.BM25.load(str(directory(src, "bm25")), mmap=True, load_corpus=False)
    items = []
    for sp, x in POP:
        if x["source"] == src:
            items.append((sp, x))
    plans = {
        s: json.loads((ROOT / s / src / "queries.json").read_text(encoding="utf8"))
        for s in ["test", "train"]
    }
    texts = {}
    for sp, x in items:
        p = extract(x["question"])
        for t in [*plans[sp][x["id"]].values(), p.intended, *p.topics]:
            texts[t] = None
    vectors = {}
    for m in ["e5", "bge"]:
        enc = Encoder(m)
        order = sorted(texts, key=len)
        print(src, m, len(order), "unique queries", flush=True)
        vectors[m] = dict(zip(order, enc.encode(order)))
        del enc
    device = "cuda" if torch.cuda.is_available() else "cpu"
    matrices = {
        m: torch.from_numpy(
            np.memmap(
                directory(src, m) / "vectors.f32", mode="c", dtype="float32"
            ).reshape(len(ids), -1)
        ).to(device)
        for m in vectors
    }
    weights = {
        m: json.loads((Path("results/frozen") / m / (src + ".json")).read_text())[
            "weight"
        ]
        for m in C["systems"]
    }
    for n, (sp, x) in enumerate(items):
        dest = ROOT / sp / src / "runs" / (x["id"] + ".json")
        if dest.exists():
            continue
        q = plans[sp][x["id"]]
        p = extract(x["question"])
        strings = list(dict.fromkeys(q.values()))
        pools = {}
        for t in strings:
            a = lex.get_scores(Search.terms(None, t))
            pools[t] = {"bm25": (i := top(a), a[i])}
        for m, mat in matrices.items():
            emb = torch.from_numpy(np.stack([vectors[m][t] for t in strings])).to(
                device
            )
            for t, a in zip(strings, (emb @ mat.T).cpu().numpy()):
                i = top(a)
                pools[t][m] = (i, a[i])
        for r in pools.values():
            i, s = fuse([r["bm25"][0], r["e5"][0]])
            r["hybrid"] = i, s
        local = [p.intended, *p.topics]
        sparse = [lex.get_scores(Search.terms(None, t)) for t in local]
        results = {}
        for m in C["systems"]:
            rankings = {k: pools[t][m][0] for k, t in q.items()}
            for name, base in [
                ("combined", "cleaned_intent"),
                ("protected_only", "intent_history"),
            ]:
                idx, raw = pools[q[base]][m]
                a = np.stack([s[idx] for s in sparse])
                if m != "bm25":
                    dense = "e5" if m == "hybrid" else m
                    emb = torch.from_numpy(
                        np.stack([vectors[dense][t] for t in local])
                    ).to(device)
                    b = (
                        (emb @ matrices[dense][torch.as_tensor(idx, device=device)].T)
                        .cpu()
                        .numpy()
                    )
                    a = (
                        b
                        if m != "hybrid"
                        else np.stack([local_rrf(u, v) for u, v in zip(a, b)])
                    )
                rankings[name] = idx[protected(raw, a[0], a[1:], weights[m])]
            results[m] = {}
            for name, idx in rankings.items():
                docs = [ids[i] for i in idx]
                assert len(set(docs)) == 100
                met = metrics(docs, x)
                assert met["annotated"]
                met["success"] = int(met["hit10"] and not met["stale_hit10"])
                results[m][name] = dict(indices=idx.tolist(), metrics=met)
        save(dest, results)
        if n % 25 == 0:
            print(src, sp, n, len(items), flush=True)
    print("complete", src, len(items), flush=True)


if __name__ == "__main__":
    POP = list(population())
    manifest = {
        str(f): digest(f)
        for f in [
            Path(__file__),
            Path("config.yaml"),
            *Path("data/benchmark").glob("*.jsonl"),
            *Path("results/frozen").glob("*/*.json"),
            *[
                Path("research") / (m + ".py")
                for m in [
                    "retrieval",
                    "extraction",
                    "exp16",
                    "preprocessing",
                    "evaluation",
                    "indexing",
                ]
            ],
        ]
    }
    path = ROOT / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise RuntimeError("Archive previous exp17 outputs before changing protocol")
    save(path, manifest)
    print("eligible", len(POP), flush=True)
    prepare()
    for src in ["coral", "orquac", "topiocqa"]:
        run(src)
