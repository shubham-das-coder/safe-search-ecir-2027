from itertools import batched
import sys

import faiss
import numpy as np
import torch
from tqdm import tqdm
from transformers import AutoModel, AutoTokenizer

from common import rows, write


def top_hits(index, vectors, k):
    # The Windows FAISS wheel and PyTorch load incompatible OpenMP runtimes.
    # IndexFlatIP stores the normalized float32 vectors unchanged.
    if sys.platform != "win32":
        return index.search(vectors, k)
    scores = vectors @ index.reconstruct_n(0, index.ntotal).T
    labels = np.argpartition(-scores, k-1, axis=1)[:, :k]
    return np.take_along_axis(scores, labels, axis=1), labels


class Encoder:
    def __init__(self, cfg, name):
        self.cfg = cfg
        options = dict(revision=cfg["revisions"][name])
        repo = cfg["models"][name]
        self.tokenizer = AutoTokenizer.from_pretrained(repo, **options)
        self.model = AutoModel.from_pretrained(repo, **options).to(cfg["device"]).eval()
        self.revision = self.model.config._commit_hash

    @torch.inference_mode()
    def encode(self, texts, prefix="query: "):
        chunks = []
        # Limit padding while preserving the caller's document/query order.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        for indices in batched(order, self.cfg["batch"]):
            group = [texts[i] for i in indices]
            inputs = self.tokenizer([prefix+t for t in group], padding=True, truncation=True,
                                    max_length=self.cfg["max_tokens"], return_tensors="pt")
            inputs = inputs.to(self.cfg["device"])
            h = self.model(**inputs).last_hidden_state
            m = inputs.attention_mask.unsqueeze(-1)
            pooled = (h*m).sum(1)/m.sum(1)
            chunks.append(torch.nn.functional.normalize(pooled, dim=1).cpu().numpy())
        return np.ascontiguousarray(np.concatenate(chunks)[np.argsort(order)], dtype="float32")


class Dense:
    def __init__(self, corpus, root, encoder):
        self.encoder = encoder
        self.shards = []
        root.mkdir(parents=True, exist_ok=True)
        manifest = root / "manifest.jsonl"
        if not manifest.exists():
            names = []
            for i, group in enumerate(tqdm(batched(rows(corpus), encoder.cfg["shard"]), desc="FAISS")):
                path = root / f"{i}.faiss"
                if not path.exists():
                    vectors = encoder.encode([x["title"]+" "+x["text"] for x in group], "passage: ")
                    index = faiss.IndexFlatIP(vectors.shape[1])
                    index.add(vectors)
                    write(path.with_suffix(".jsonl"), (x["doc_id"] for x in group))
                    faiss.write_index(index, str(path)+".part")
                    (root / (path.name+".part")).replace(path)
                names.append(path.name)
            write(manifest, names)
        self.shards = [root / s for s in rows(manifest)]

    def search(self, queries):
        if not queries:
            return
        vectors = self.encoder.encode(queries)
        best = [[] for _ in queries]
        for path in tqdm(self.shards, desc="Search"):
            idx = faiss.read_index(str(path))
            ids = list(rows(path.with_suffix(".jsonl")))
            for start in range(0, len(queries), 512):
                scores, labels = top_hits(idx, vectors[start:start+512], min(100, idx.ntotal))
                for j, (ss, ll) in enumerate(zip(scores, labels)):
                    cur = best[start+j]
                    cur.extend((ids[k], float(s)) for s, k in zip(ss, ll) if k >= 0)
                    cur.sort(key=lambda v: (-v[1], v[0]))
                    del cur[100:]
        yield from best
