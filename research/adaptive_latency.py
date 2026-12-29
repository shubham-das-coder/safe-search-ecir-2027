"""Warm single-string timings for the proposed pipeline, no result caches."""

from .adaptive_figures import *
from .indexing import lexical


def profile():
    import bm25s, torch

    path = ROOT / "latency.json"
    data = read(path) if path.exists() else {}
    for sp in ["test", "train", "development", "external", "unseen"]:
        if sp in data:
            continue
        ext = sp in ["external", "unseen"]
        if ext:
            p = Path("results/exp22/full" if sp == "external" else "results/exp24/full")
            if not (p / "done.json").exists():
                continue
            pop = read(p / "population/protocol.json")
            xs = list(pop["cases"].values())
        else:
            xs = (
                list(development())
                if sp == "development"
                else [x for s, x in population() if sp == s]
            )
        import random

        random.Random(42).shuffle(xs)
        src = "mantis" if ext else "coral"
        sample = [clean(x) for x in xs if x["source"] == src][:13]
        limits = read(LOCK)["best"]["limits"]
        model = selector()
        rec = []
        for y in sample:
            start = time.perf_counter()
            h = y["history"]
            s = model.score(extract(y["question"]).intended, turns(h))
            mid = time.perf_counter()
            v = policy(features(y, s), limits)
            q = context(y["question"], select(h, s, FIX.index(v)))
            rec.append(
                dict(
                    id=y["id"],
                    q=q,
                    turns=len(h),
                    ce_ms=1000 * (mid - start),
                    policy_ms=1000 * (time.perf_counter() - mid),
                )
            )
        del model
        if ext:
            lex = bm25s.BM25(k1=C["k1"], b=C["b"], method="lucene")
            lex.index(lexical(pop["docs"]), show_progress=False)
        else:
            lex = bm25s.BM25.load(
                str(directory(src, "bm25")), mmap=True, load_corpus=False
            )
        for m in C["systems"]:
            if m in ["e5", "bge"]:
                enc = Encoder(m)
                if ext:
                    vectors = np.load(p / src / (m + "_docs.npy"))
                else:
                    d = directory(src, m)
                    vectors = np.memmap(
                        d / "vectors.f32", mode="c", dtype="float32"
                    ).reshape(read(d / "done.json")["n"], -1)
                mat = torch.from_numpy(vectors).to(enc.device)
            for r in rec:
                q = r["q"]
                start = time.perf_counter()
                if m == "bm25":
                    a = top(lex.get_scores(Search.terms(None, q)))
                elif m == "hybrid":
                    a = fuse([r["bm25"], r["e5"]])[0]
                else:
                    a = top(
                        (torch.from_numpy(enc.encode([q])).to(enc.device) @ mat.T)
                        .cpu()
                        .numpy()[0]
                    )
                r[m + "_ms"] = 1000 * (time.perf_counter() - start)
                if m == "hybrid":
                    r[m + "_ms"] += r["bm25_ms"] + r["e5_ms"]
                r[m] = a.tolist()
            if m in ["e5", "bge"]:
                del mat, enc, vectors
        data[sp] = [
            {k: v for k, v in r.items() if k not in C["systems"] + ["q"]}
            for r in rec[1:]
        ]
        save(path, data)
        print("timed", sp, flush=True)
    for i in range(21, 26):
        if not (output(i) / "summary.csv").exists():
            continue
        rows = []
        for sp in sorted({r["group"] for r in load(i, "summary")}):
            rec = data[sp]
            for m in C["systems"]:
                total = [r[m + "_ms"] + r["policy_ms"] + r["ce_ms"] for r in rec]
                rows.append(
                    dict(
                        group=sp,
                        source="mantis" if sp in ["external", "unseen"] else "coral",
                        system=m,
                        variant="adaptive",
                        n=len(rec),
                        mean_ms=np.mean(total),
                        median_ms=np.median(total),
                        search_ms=avg(rec, m + "_ms"),
                        selector_ms=avg(rec, "ce_ms"),
                        decision_ms=avg(rec, "policy_ms"),
                        pairs=avg(rec, "turns"),
                    )
                )
        write(i, "latency", rows)


if __name__ == "__main__":
    profile()
