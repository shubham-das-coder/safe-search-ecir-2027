"""Lock the retrieval and evaluation policy before opening held-out conversations."""

from .exp22 import *
from .exp18 import ROOT as TEST
from .statistics import paired, holm

MET = [
    "mrr10",
    "recall100",
    "exposure10",
    "weighted10",
    "stale_hit10",
    "hit10",
    "success",
    "recall10",
    "ndcg10",
]
CORE = ["success", "mrr10", "exposure10", "recall10", "ndcg10"]
LOCK = ROOT / "frozen/protocol.json"


def assess(xs, scores, src, ids, paths):
    limits = read(LOCK)["best"]["limits"]
    out = {}
    for path in paths:
        for m, k, g in rankings(path, src):
            if k not in xs:
                continue
            arms = out.setdefault((m, k), {})
            for v, a in g.items():
                assert (
                    len(set(a)) == len(a) == 100 and min(a) >= 0 and max(a) < len(ids)
                )
                r = metrics([ids[j] for j in a], xs[k])
                r["success"] = (
                    int(r["hit10"] and not r["stale_hit10"]) if r["annotated"] else None
                )
                arms[v] = r
    for (m, k), g in out.items():
        x = xs[k]
        start = time.perf_counter_ns()
        f = features(clean(x), scores[k])
        v = policy(f, limits)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        for omit in f:
            g["without_" + omit] = g[policy(f, limits, omit)]
        g["adaptive"] = g[v]
        g["oracle"] = g[max(FIX, key=lambda a: (g[a]["success"] or 0, g[a]["mrr10"]))]
        yield m, k, g, v, f, elapsed


def run_locked():
    fetch()
    files = [
        ARCHIVE,
        LOCK,
        Path("requirements.txt"),
        Path("assets.json"),
        *Path("research").glob("exp2[124].py"),
        Path("research/statistics.py"),
        Path("research/transfer_dev.py"),
        *DATA.glob("merged*json"),
        *[
            p
            for p in Path("models").rglob("*")
            if p.is_file() and p.suffix in [".json", ".txt", ".safetensors", ".bin"]
        ],
    ]
    for i in (22, 24):
        freeze(Path(f"results/exp{i}/full"), files)
    seen = set()
    for split in ["dev", "train", "test"]:
        for x in benchmark(split):
            for q in [x["question"], *[t["question"] or "" for t in x["history"]]]:
                seen.add(("text", key(q)))
                seen.add(("initial", key(q)))
    prepare("train", seen)
    external(22, "dev", seen)
    external(24, "test", seen)


if __name__ == "__main__":
    run_locked()
