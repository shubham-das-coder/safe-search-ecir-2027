import gc, time, itertools
import numpy as np
from .common import *


def lexical(texts):
    import bm25s

    return bm25s.tokenize(texts, stopwords="en", show_progress=False)


def directory(src, m):
    return Path("indexes") / src / m


def build_sparse(src, p):
    import bm25s

    model = bm25s.BM25(k1=C["k1"], b=C["b"], method="lucene")
    tok = lexical([passage(d) for d in corpus(src)])
    model.index(tok)
    model.save(str(p))
    save(p / "done.json", dict(n=len(tok.ids), k1=C["k1"], b=C["b"]))


class Encoder:
    def __init__(self, m):
        import torch
        from transformers import AutoTokenizer, AutoModel

        self.m = m
        torch.manual_seed(C["seed"])
        torch.set_num_threads(C["threads"])
        self.device = (
            "cuda" if C["device"] != "cpu" and torch.cuda.is_available() else "cpu"
        )
        path = "models/" + C["models"][m]
        self.tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model = AutoModel.from_pretrained(path, local_files_only=True).eval()
        try:
            self.model.to(self.device)
        except RuntimeError:
            self.device = "cpu"
            self.model.cpu()
        self.batch = {True: C["query_batch"], False: C["document_batch"]}

    def encode(self, texts, query=True):
        import torch

        pre = (
            ("query: " if query else "passage: ")
            if self.m == "e5"
            else (
                "Represent this sentence for searching relevant passages: "
                if query
                else ""
            )
        )
        prefix = self.tok.encode(pre, add_special_tokens=False)
        room = C["length"] - len(prefix) - 2
        out = []
        i = 0
        while i < len(texts):
            size = self.batch[query]
            chunk = texts[i : i + size]

            def step():
                ids = self.tok(chunk, add_special_tokens=False, verbose=False)[
                    "input_ids"
                ]
                seq = [
                    self.tok.build_inputs_with_special_tokens(
                        prefix + (x[-room:] if query else x[:room])
                    )
                    for x in ids
                ]
                batch = self.tok.pad(
                    {"input_ids": seq}, padding=True, return_tensors="pt", verbose=False
                ).to(self.device)
                with torch.inference_mode(), torch.autocast(
                    "cuda", enabled=self.device == "cuda"
                ):
                    z = self.model(**batch).last_hidden_state.float()
                    mask = batch.attention_mask.unsqueeze(-1)
                    v = (z * mask).sum(1) / mask.sum(1) if self.m == "e5" else z[:, 0]
                    return torch.nn.functional.normalize(v).cpu().numpy()

            try:
                out.append(step())
                i += len(chunk)
                continue
            except RuntimeError as err:
                if "out of memory" not in str(err).lower():
                    raise
            gc.collect()
            torch.cuda.empty_cache()
            if size > 1:
                self.batch[query] = size // 2
            elif self.device == "cuda":
                self.device = "cpu"
                self.model.cpu()
            else:
                raise MemoryError
        return np.concatenate(out)

    def peak(self):
        import torch

        return (
            torch.cuda.max_memory_allocated() / 2**20
            if torch.cuda.is_available()
            else 0
        )


def build_dense(src, p, enc):
    from .flat import write

    n = sum(1 for _ in corpus(src))
    d = enc.model.config.hidden_size
    progress = p / "progress.json"
    start = json.loads(progress.read_text()) if progress.exists() else 0
    mat = np.memmap(
        p / "vectors.f32", dtype="float32", mode="r+" if start else "w+", shape=(n, d)
    )
    docs = itertools.islice(corpus(src), start, None)
    for i in range(start, n, C["checkpoint"]):
        batch = [passage(x) for x in itertools.islice(docs, C["checkpoint"])]
        order = sorted(range(len(batch)), key=lambda j: len(batch[j]))
        mat[i + np.array(order)] = enc.encode([batch[j] for j in order], False)
        mat.flush()
        save(progress, i + len(batch))
        print(src, enc.m, i + len(batch), n, enc.peak(), flush=True)
    write(p, C["threads"], n, d)
    save(p / "done.json", dict(n=n, peak_MiB=enc.peak(), device=enc.device))


def build(systems, sources):
    for m in ("bm25", "e5", "bge"):
        if m not in systems and not ("hybrid" in systems and m != "bge"):
            continue
        enc = None
        for src in sources:
            p = directory(src, m)
            if (p / "done.json").exists():
                continue
            p.mkdir(parents=True, exist_ok=True)
            start = time.perf_counter()
            if m == "bm25":
                build_sparse(src, p)
            else:
                if enc is None:
                    enc = Encoder(m)
                build_dense(src, p, enc)
            print(m, src, time.perf_counter() - start, flush=True)
            gc.collect()
        if enc:
            import torch

            del enc
            gc.collect()
            torch.cuda.empty_cache()


if __name__ == "__main__":
    import sys

    build([sys.argv[1]], sys.argv[2:] or C["sources"])
