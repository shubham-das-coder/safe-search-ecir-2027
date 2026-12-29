"""A frozen conversational rewrite baseline. No answer generation."""

import gc
import numpy as np
from .common import C, Path, save, digest, corpus, json
from .fetch_canard import MODEL, SHA
from .exp17 import population
from .preprocessing import clean
from .evaluation import metrics
from .retrieval import Search, top, Encoder, directory, fuse

ROOT = Path("results/canard")


def rewrite(items):
    import torch
    from transformers import T5Tokenizer, T5ForConditionalGeneration

    if digest(MODEL / "pytorch_model.bin") != SHA:
        raise ValueError("Unexpected weights")
    torch.set_num_threads(4)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = T5Tokenizer.from_pretrained(MODEL, local_files_only=True, legacy=True)
    tok.truncation_side = "left"
    model = (
        T5ForConditionalGeneration.from_pretrained(
            MODEL, local_files_only=True, weights_only=True
        )
        .eval()
        .to(device)
    )
    data = []
    for split, x in items:
        y = clean(x)
        text = " ||| ".join(
            [line for pair in y["history"] for line in pair if line] + [y["question"]]
        )
        data.append((len(text), x["id"], text))
    data.sort()
    for i in range(0, len(data), 8):
        path = ROOT / "queries" / f"{i:04}.json"
        if path.exists():
            continue
        sub = data[i : i + 8]
        batch = tok(
            [z[2] for z in sub],
            padding=True,
            truncation=True,
            max_length=512,
            return_tensors="pt",
        ).to(device)
        with torch.inference_mode():
            gen = model.generate(
                **batch, max_new_tokens=64, do_sample=False, num_beams=1
            )
        outputs = tok.batch_decode(gen, skip_special_tokens=True)
        save(path, {x[1]: s for x, s in zip(sub, outputs)})
        if i % 40 == 0:
            print("rewrites", i, len(data), flush=True)


def rank_queries(items):
    import bm25s
    import torch

    rewritten = {}
    for p in sorted((ROOT / "queries").glob("*.json")):
        rewritten.update(json.loads(p.read_text(encoding="utf8")))
    assert set(rewritten) == {x["id"] for sp, x in items}
    print("empty rewrites", sum(not t.strip() for t in rewritten.values()), flush=True)
    for src in C["sources"]:
        dest = ROOT / (src + ".json")
        if dest.exists():
            continue
        ids = [x["doc_id"] for x in corpus(src)]
        sub = [x for sp, x in items if x["source"] == src]
        queries = [rewritten[x["id"]].strip() or x["question"] for x in sub]
        lex = bm25s.BM25.load(str(directory(src, "bm25")), mmap=True, load_corpus=False)
        ranks = {"bm25": [top(lex.get_scores(Search.terms(None, q))) for q in queries]}
        for m in ["e5", "bge"]:
            enc = Encoder(m)
            a = torch.from_numpy(enc.encode(queries)).to(enc.device)
            mat = torch.from_numpy(
                np.memmap(
                    directory(src, m) / "vectors.f32", mode="c", dtype="float32"
                ).reshape(len(ids), -1)
            ).to(enc.device)
            ranks[m] = [
                top(r) for batch in a.split(16) for r in (batch @ mat.T).cpu().numpy()
            ]
            del enc, mat, a
        ranks["hybrid"] = [fuse(pair)[0] for pair in zip(ranks["bm25"], ranks["e5"])]
        out = {}
        for j, x in enumerate(sub):
            out[x["id"]] = {}
            for m, rs in ranks.items():
                idx = rs[j]
                assert len(set(idx)) == 100
                met = metrics([ids[i] for i in idx], x)
                met["success"] = int(met["hit10"] and not met["stale_hit10"])
                out[x["id"]][m] = dict(metrics=met, indices=idx.tolist())
        save(dest, out)
        print("ranked", src, len(sub), flush=True)


if __name__ == "__main__":
    items = list(population())
    files = [
        Path(__file__),
        Path("research/exp17.py"),
        Path("config.yaml"),
        *Path("data/benchmark").glob("*.jsonl"),
    ]
    manifest = {str(p): digest(p) for p in files}
    meta = ROOT / "protocol.json"
    if meta.exists() and json.loads(meta.read_text()) != manifest:
        raise RuntimeError("Archive obsolete CANARD runs before starting")
    save(meta, manifest)
    rewrite(items)
    gc.collect()
    rank_queries(items)
