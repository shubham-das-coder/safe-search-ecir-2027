"""Shared ranking and checkpoint writer for the extended experiments."""

import gc
import json
import time
from pathlib import Path
import numpy as np
from .common import C, benchmark, corpus, digest, save, stratify
from .preprocessing import clean, context
from .evaluation import metrics
from .retrieval import Search, Encoder, directory, fuse, top


def output(exp, mode):
    return Path("results") / f"exp{exp:02}" / mode


def corrections(mode, sources):
    data = [
        x
        for x in benchmark("test")
        if x["source"] in sources and x["tier"] == "Correction"
    ]
    return stratify(data, C["sample"]) if mode == "sample" else data


def dense_rank(enc, matrix, texts):
    import torch

    vectors = enc.encode(texts)
    if enc.device != str(matrix.device).split(":")[0]:
        raise RuntimeError("Encoder changed device during this run")
    scores = torch.from_numpy(vectors).to(matrix.device) @ matrix.T
    for row in scores.cpu().numpy():
        idx = top(row)
        yield idx, row[idx]


def rank_source(src, model, items, dest, cuda, signature):
    import torch

    start = time.perf_counter()
    dest.mkdir(parents=True, exist_ok=True)
    seal = dest / "inputs.json"
    if seal.exists() and json.loads(seal.read_text()) != signature:
        raise ValueError(f"Inputs changed in {dest}. Use a fresh output directory.")
    save(seal, signature)
    if (dest / "done.json").exists():
        return
    search = enc = matrix = None
    device = "cpu"
    if model == "bm25":
        search = Search(src, model)
        ids = search.ids
    else:
        ids = [d["doc_id"] for d in corpus(src)]
        if model != "hybrid":
            enc = Encoder(model)
            device = enc.device
            if cuda and device != "cuda":
                raise RuntimeError("CUDA required for dense ranking")
            if device == "cuda":
                torch.cuda.reset_peak_memory_stats()
            folder = directory(src, model)
            assert json.loads((folder / "done.json").read_text())["n"] == len(ids)
            vec = np.memmap(folder / "vectors.f32", mode="c", dtype="float32").reshape(
                len(ids), -1
            )
            matrix = torch.from_numpy(vec).to(device)
    print(src, model, device, len(items), flush=True)
    for offset in range(0, len(items), 48):
        batch = items[offset : offset + 48]
        path = dest / f"{offset:05}.jsonl"
        if path.exists():
            continue
        texts = [context(q, h) for _, _, q, h, _ in batch]
        if model == "hybrid":

            def parts(m):
                with (dest.parent.parent / m / src / path.name).open(
                    encoding="utf8"
                ) as f:
                    return [json.loads(line) for line in f]

            left, right = parts("bm25"), parts("e5")
            assert (
                [(r["id"], r["variant"]) for r in left]
                == [(r["id"], r["variant"]) for r in right]
                == [(x["id"], v) for x, v, *_ in batch]
            )
            ranks = (fuse([a["indices"], b["indices"]]) for a, b in zip(left, right))
        elif search:
            ranks = map(search.search, texts)
        else:
            ranks = dense_rank(enc, matrix, texts)
        tmp = path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf8") as f:
            for (x, v, q, h, meta), (idx, scores) in zip(batch, ranks, strict=True):
                docs = [ids[i] for i in idx]
                m = metrics(docs, x)
                m["success"] = (
                    int(m["hit10"] and not m["stale_hit10"]) if m["annotated"] else None
                )
                row = dict(
                    id=x["id"],
                    conversation=x["conversation_id"],
                    source=src,
                    system=model,
                    variant=v,
                    question=q,
                    history=h,
                    meta=meta,
                    indices=idx.tolist(),
                    ids=docs,
                    scores=scores.tolist(),
                    metrics=m,
                )
                f.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        tmp.replace(path)
        if offset % 480 == 0:
            print(src, model, offset + len(batch), flush=True)
    if search:
        search.close()
    save(
        dest / "done.json",
        dict(
            n=len(items),
            device=device,
            seconds=time.perf_counter() - start,
            gpu=torch.cuda.get_device_name() if device == "cuda" else None,
            peak_MiB=enc.peak() if enc else 0,
        ),
    )


def retrieve(exp, module, mode, systems, sources, cuda=False, custom=None, root=None):
    import hashlib
    import torch

    if cuda and not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA is unavailable")
    root = root or output(exp, mode)
    data = corrections(mode, sources) if custom is None else custom
    models = set(systems)
    if "hybrid" in models:
        models.update(["bm25", "e5"])
    for src in sources:
        items = []
        for x in data:
            if x["source"] == src:
                for v, q, h, meta in module.variants(clean(x)):
                    items.append((x, v, q, h, meta))
        if not items:
            continue
        signature = dict(
            sha256=hashlib.sha256(
                json.dumps(items, sort_keys=True).encode()
            ).hexdigest(),
            config=digest("config.yaml"),
            ranker=digest(__file__),
            cuda=cuda,
        )
        for model in ("e5", "bge", "bm25", "hybrid"):
            if model in models:
                rank_source(src, model, items, root / model / src, cuda, signature)
                gc.collect()
                torch.cuda.empty_cache()
