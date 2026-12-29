"""Read-only revalidation of the pre-existing full rankings for the paper."""

from collections import defaultdict
import math
from .common import C, benchmark, corpus, rows, json, Path, save
from .evaluation import metrics
from .exp11 import build
from .paper_metrics import OUT
from . import check_runs


def run():
    # Direct only the verifier's inventory into the paper directory.
    original = check_runs.save
    try:
        check_runs.save = lambda path, obj: save(OUT / "verified_original.json", obj)
        check_runs.check("full", C["systems"])
    finally:
        check_runs.save = original
    corrections = {x["id"]: x for x in benchmark("test") if x["tier"] == "Correction"}
    pilot = {(x["id"], x["tier"]): x for x in build(list(corrections.values()), {})}
    assert len(pilot) == 112
    counts = defaultdict(int)
    for src in C["sources"]:
        docs = [d["doc_id"] for d in corpus(src)]
        valid = set(docs)
        for exp in (9, 11, 12, 13, 14, 15, 16):
            for s in C["systems"]:
                folder = Path(f"results/exp{exp:02}/full") / s / src
                if exp == 11 and src == "coral":
                    continue
                n = json.loads((folder / "done.json").read_text())["n"]
                seen = set()
                for path in folder.glob("*.jsonl"):
                    for r in rows(path):
                        key = r["id"], r["variant"]
                        assert key not in seen
                        seen.add(key)
                        x = pilot[key] if exp == 11 else corrections[key[0]]
                        assert r["source"] == x["source"] == src and r["system"] == s
                        assert x["conversation_id"] == r["conversation"]
                        ids = r["ids"]
                        assert len(ids) == len(set(ids)) == len(r["scores"]) == 100
                        assert all(math.isfinite(t) for t in r["scores"])
                        assert valid.issuperset(ids)
                        if "indices" in r:
                            assert ids == [docs[i] for i in r["indices"]]
                        m = metrics(ids, x)
                        assert all(m[k] == r["metrics"][k] for k in m)
                        assert r["metrics"]["success"] == int(
                            m["hit10"] and not m["stale_hit10"]
                        )
                assert len(seen) == n
                counts[f"{exp}/{s}"] += n
            print(src, exp, flush=True)
    for key, n in counts.items():
        i = int(key.split("/")[0])
        assert (
            n
            == {
                9: 1239 * 6,
                11: 112,
                12: 448 * 7 + 231,
                13: 448 * 7,
                14: 448,
                15: 448 * 8,
                16: 1239 * 18,
            }[i]
        ), (key, n)
    save(OUT / "verified_extensions.json", dict(counts))


if __name__ == "__main__":
    run()
