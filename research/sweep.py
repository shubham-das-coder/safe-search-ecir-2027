"""Shared full-collection retrieval and deterministic checkpoints for Experiments 18-20."""

from pathlib import Path
import json, hashlib, gc
import numpy as np
from .common import C, save, digest, corpus
from .retrieval import Search, Encoder, top, fuse, directory, rank
from .preprocessing import turns, context
from .exp16 import CrossEncoder
from .exp17 import CE
from .evaluation import metrics


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def guard(root, values):
    manifest = root / "protocol.json"
    if manifest.exists() and read(manifest) != values:
        raise ValueError(f"Protocol changed. Archive {root} first.")
    save(manifest, values)


def freeze(root, files):
    paths = [
        Path(__file__),
        Path("config.yaml"),
        *Path("data/benchmark").glob("*.jsonl"),
        *[
            Path("research") / (m + ".py")
            for m in [
                "common",
                "retrieval",
                "indexing",
                "exp16",
                "exp17",
                "evaluation",
                "extraction",
                "preprocessing",
            ]
        ],
        *map(Path, files),
    ]
    guard(root, {str(p.resolve().relative_to(Path.cwd())): digest(p) for p in paths})


def selector():
    import torch

    torch.set_num_threads(4)
    return CrossEncoder(CE, "cuda" if torch.cuda.is_available() else "cpu")


def select(h, scores, k):
    assert len(h) == len(scores) and np.isfinite(scores).all()
    return [h[int(j)] for j in sorted(rank(scores)[:k])]


def queries(x, scores):
    h = x["history"]
    q = x["question"]
    return {
        **{f"top{k}": context(q, select(h, scores, k)) for k in [1, 2, 3, 5]},
        "all": context(q, h),
        "alone": q,
        "recent2": context(q, h[-2:]),
    }


def checkpoint(path, arr):
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        np.save(f, arr)
    tmp.replace(path)


def search(root, source, plans, external=None):
    """One row of corpus indices per unique string. No labels enter ranking."""
    import torch, bm25s

    root = root / source
    items = sorted(
        {q for forms in plans.values() for q in forms.values()},
        key=lambda s: (len(s), s),
    )
    pos = {q: i for i, q in enumerate(items)}
    mapping = {k: {v: pos[q] for v, q in p.items()} for k, p in plans.items()}
    guard(
        root,
        dict(
            items=hashlib.sha256(json.dumps(items).encode()).hexdigest(),
            mapping=hashlib.sha256(
                json.dumps(mapping, sort_keys=True).encode()
            ).hexdigest(),
        ),
    )
    save(root / "queries.json", items)
    save(root / "map.json", mapping)
    results = {}
    for name in ["bm25", "e5", "bge", "hybrid"]:
        f = root / (name + ".npy")
        if not f.exists():
            print(root, name, len(items), flush=True)
            if name == "bm25":
                if external is None:
                    lex = bm25s.BM25.load(
                        str(directory(source, name)), mmap=True, load_corpus=False
                    )
                else:
                    from .indexing import lexical

                    lex = bm25s.BM25(k1=C["k1"], b=C["b"], method="lucene")
                    lex.index(lexical(external), show_progress=False)
                arr = np.stack(
                    [top(lex.get_scores(Search.terms(None, q))) for q in items]
                )
                del lex
            elif name == "hybrid":
                arr = np.stack(
                    [
                        fuse(pair)[0]
                        for pair in zip(results["bm25"], results["e5"], strict=True)
                    ]
                )
            else:
                enc = Encoder(name)
                if external is not None:
                    p = root / (name + "_docs.npy")
                    if not p.exists():
                        checkpoint(p, enc.encode(external, False))
                    vectors = np.load(p)
                else:
                    d = directory(source, name)
                    vectors = np.memmap(
                        d / "vectors.f32", mode="c", dtype="float32"
                    ).reshape(read(d / "done.json")["n"], -1)
                mat = torch.from_numpy(vectors).to(enc.device)
                chunks = []
                for start in range(0, len(items), 256):
                    chunk = root / (name + f"_{start:05}.npy")
                    if not chunk.exists():
                        emb = torch.from_numpy(
                            enc.encode(items[start : start + 256])
                        ).to(enc.device)
                        a = np.stack(
                            [
                                top(r)
                                for part in emb.split(16)
                                for r in (part @ mat.T).cpu().numpy()
                            ]
                        )
                        checkpoint(chunk, a)
                    chunks.append(np.load(chunk))
                arr = np.vstack(chunks)
                del mat, enc, vectors
                gc.collect()
                torch.cuda.empty_cache()
            checkpoint(f, arr.astype(np.int32))
        results[name] = np.load(f)
        assert results[name].shape == (len(items), 100)
    print("ranked", root, len(plans), flush=True)


def rankings(root, src):
    folder = root / src
    mapping = read(folder / "map.json")
    for s in C["systems"]:
        a = np.load(folder / (s + ".npy"))
        for k, arms in mapping.items():
            yield s, k, {v: a[i] for v, i in arms.items()}


def evaluate(indices, ids, x):
    assert (
        len(indices) == len(set(indices)) == 100
        and min(indices) >= 0
        and max(indices) < len(ids)
    )
    m = metrics([ids[j] for j in indices], x)
    assert m["annotated"]
    m["success"] = int(m["hit10"] and not m["stale_hit10"])
    return m
