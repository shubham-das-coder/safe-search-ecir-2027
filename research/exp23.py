"""Compare frozen rankings. No official writer or retriever weights substituted."""

from .exp24 import *
from .common import rows
from .exp17 import population
from .exp20 import ROOT as SEM


def enrich(src, xs, d, scores, ids):
    for m, k, g in rankings(SEM, src):
        if k in xs:
            d[m, k]["raw_top2"] = evaluate(g["raw_top2"], ids, xs[k])
    can = read(Path("results/canard") / (src + ".json"))
    for k, x in xs.items():
        if x["source"] != src:
            continue
        old = read(Path("results/exp17/test") / src / "runs" / (k + ".json"))
        for m, arms in old.items():
            g = d[m, k]
            for v in [
                "user",
                "random",
                "cleaned",
                "cleaned_intent",
                "combined",
                "protected_only",
                "intent_history",
                "rewrite",
            ]:
                g[v] = evaluate(arms[v]["indices"], ids, x)
            g["canard"] = can[k][m]["metrics"]
            g["memory_proxy"] = g["cleaned_intent"]
            g["history_proxy"] = g[FIX[min(2, sum(z > 0 for z in scores[k]))]]
    for m in C["systems"]:
        for n, v in [
            (7, "esens_rules"),
            (7, "proposed"),
            (16, "selective"),
            (16, "cross_encoder"),
        ]:
            folder = Path(f"results/exp{n:02}/full") / m / src
            for p in sorted((folder / v if n == 7 else folder).glob("*.jsonl")):
                for r in rows(p):
                    k = r["id"]
                    if k in xs and r["variant"] == v:
                        a = r["metrics"]
                        a["success"] = int(a["hit10"] and not a["stale_hit10"])
                        d[m, k][v] = a
