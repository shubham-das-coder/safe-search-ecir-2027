"""Offline integration check on a temporary index, separate from the study."""

from .common import *
from .indexing import Encoder, build_dense, build_sparse
from .retrieval import Search
from .reranking import components
import os, gc
import numpy as np


def smoke():
    import torch

    base = Path.cwd()
    old = C["models"].copy()
    print("torch", torch.__version__, "cuda", torch.cuda.is_available(), flush=True)
    tmp = Path(".cache/smoke")
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        path = Path(tmp).resolve()
        os.chdir(path)
        (path / "data/corpus").mkdir(parents=True, exist_ok=True)
        for name, model in old.items():
            local = path / "models" / model
            local.mkdir(parents=True, exist_ok=True)
            for f in (base / "models" / model).glob("*"):
                if not (local / f.name).exists():
                    (local / f.name).hardlink_to(f)
        with open("data/corpus/check.jsonl", "w", encoding="utf8") as f:
            for i, x in enumerate(
                [
                    "lions in Africa",
                    "tigers in India",
                    "marine ecology",
                    "ocean water",
                    "feline biology",
                ]
                * 21
            ):
                print(
                    json.dumps(dict(doc_id=str(i), title="", section="", text=x)),
                    file=f,
                )
        for m in C["systems"]:
            p = Path("indexes/check") / m
            p.mkdir(parents=True, exist_ok=True)
            if m == "bm25":
                build_sparse("check", p)
            elif m != "hybrid":
                enc = Encoder(m)
                vectors = enc.encode(["lions", "tigers", "the " * 600 + "India"])
                assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
                build_dense("check", p, enc)
                del enc
                gc.collect()
                torch.cuda.empty_cache()
            s = Search("check", m)
            idx, raw, a, b, h = components(
                s,
                "Not lions. What about tigers?",
                [["What about lions?", "African cats"]],
            )
            assert len(set(idx)) == 100 and all(
                np.isfinite(v).all() for v in [raw, a, b, h]
            )
            assert 0 <= h.max() <= 1.000001
            print(m, "ok", s.enc.device if s.enc else "cpu", flush=True)
            s.close()
            del s
            gc.collect()
    finally:
        os.chdir(base)


if __name__ == "__main__":
    Path(".cache").mkdir(exist_ok=True)
    smoke()
