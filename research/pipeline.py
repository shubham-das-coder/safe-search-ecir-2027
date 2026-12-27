import argparse, time
from .exp06 import share_rankings
from .common import *
from .preprocessing import clean, audit, content
from .indexing import build
from .retrieval import Search
from .reranking import tune
from .experiments import variants
from .evaluation import metrics
from .validation import validate
from .download import download


def root(e, mode):
    return Path("results") / f"exp{e:02}" / mode


def run(mode, systems, sources, experiments):
    seal = Path("results/protocol.json")
    hashes = {
        str(p): digest(p)
        for p in [
            Path("config.yaml"),
            Path("assets.json"),
            *[
                Path("research") / (n + ".py")
                for n in (
                    "extraction",
                    "preprocessing",
                    "retrieval",
                    "reranking",
                    "experiments",
                    *(f"exp{i:02}" for i in range(1, 9)),
                    "evaluation",
                    "indexing",
                    "flat",
                )
            ],
        ]
    }
    if seal.exists() and json.loads(seal.read_text()) != hashes:
        raise ValueError(
            "Protocol changed. Archive results and rebuild affected indexes before starting a new study."
        )
    save(seal, hashes)
    if 6 in experiments:
        experiments = sorted(set(experiments) | set(range(1, 6)))
    test = benchmark("test")
    if mode == "sample":
        test = stratify(test, C["sample"])
    xs = list(map(clean, test))
    labels = {x["id"]: x for x in test}
    dev = benchmark("dev")
    audit(xs, Path("results") / mode)
    audit(list(map(clean, dev)), Path("results") / "dev")
    for m in systems:
        for src in sources:
            batch = [x for x in xs if x["source"] == src]
            pending = [
                e
                for e in experiments
                if e != 6 and not (root(e, mode) / m / src / "done.json").exists()
            ]
            if not pending:
                continue
            engine = Search(src, m)
            weight = 0.0
            if {7, 8}.intersection(pending):
                frozen = Path("results/frozen") / m / (src + ".json")
                if not frozen.exists():
                    save(frozen, tune(engine, [x for x in dev if x["source"] == src]))
                weight = json.loads(frozen.read_text())["weight"]
            evidence = {}
            if 4 in pending:
                needed = {
                    i
                    for x in batch
                    if x["tier"] == "Follow-up"
                    for i in labels[x["id"]]["stale_passages"]
                }
                evidence = {
                    d["doc_id"]: content(passage(d))
                    for d in corpus(src)
                    if d["doc_id"] in needed
                }
            print(mode, m, src, pending, "lambda", weight, flush=True)
            start = time.perf_counter()
            for offset in range(0, len(batch), 50):
                paths = {e: root(e, mode) / m / src for e in pending}
                name = f"{offset:05}.jsonl"
                todo = [
                    e for e, p in paths.items() if not (p / (name + ".done")).exists()
                ]
                if not todo:
                    continue
                files = defaultdict(list)
                for x in batch[offset : offset + 50]:
                    for e, v, u, h, idx, s, meta, ms in variants(
                        x, todo, engine, weight
                    ):
                        ids = [engine.ids[j] for j in idx]
                        y = labels[x["id"]]
                        if e == 4 and "topics" in meta:
                            meta["matches"] = [
                                i
                                for i in y["stale_passages"]
                                if any(
                                    len(content(t)) >= 2 and content(t) <= evidence[i]
                                    for t in meta["topics"]
                                )
                            ]
                            meta["aligned"] = bool(meta["matches"]) and len(
                                meta["matches"]
                            ) == len(y["stale_passages"])
                        row = dict(
                            id=x["id"],
                            conversation=x["conversation"],
                            tier=x["tier"],
                            source=src,
                            system=m,
                            variant=v,
                            original=x["question"],
                            question=u,
                            history=h,
                            ids=ids,
                            scores=s.tolist(),
                            meta=meta,
                            ms=ms,
                            length=len(x["question"].split()),
                            turns=len(x["history"]),
                            stale_count=len(y.get("stale_passages") or []),
                            metrics=metrics(ids, y),
                        )
                        files[paths[e] / v / name].append(
                            json.dumps(row, ensure_ascii=False, allow_nan=False)
                        )
                for p, lines in files.items():
                    p.parent.mkdir(parents=True, exist_ok=True)
                    tmp = p.with_suffix(".tmp")
                    tmp.write_text("\n".join(lines) + "\n", encoding="utf8")
                    tmp.replace(p)
                for e in todo:
                    save(paths[e] / (name + ".done"), True)
            for e in pending:
                save(
                    root(e, mode) / m / src / "done.json",
                    dict(
                        batch_seconds=time.perf_counter() - start,
                        joint_experiments=pending,
                        peak_MiB=engine.enc.peak() if engine.enc else 0,
                        n_source=len(batch),
                    ),
                )
            engine.close()
    if 6 in experiments:
        share_rankings(root, mode, systems, sources)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "action", choices=["all", "download", "validate", "index", "run", "report"]
    )
    ap.add_argument("--mode", choices=["sample", "full"], default="sample")
    ap.add_argument("--systems", nargs="+", choices=C["systems"], default=C["systems"])
    ap.add_argument("--sources", nargs="+", choices=C["sources"], default=C["sources"])
    ap.add_argument(
        "--exp", nargs="+", type=int, choices=range(1, 17), default=list(range(1, 9))
    )
    ap.add_argument("--cuda", action="store_true", help="Require GPU for dense probes")
    ap.add_argument("--annotations", type=Path)
    ap.add_argument("--cases", type=Path, help="Externally labelled JSONL cases")
    ap.add_argument("--generators", nargs="+")
    ap.add_argument("--generator-device", choices=["cpu", "cuda"])
    ap.add_argument("--cross-encoder")
    ap.add_argument("--without-intervention", action="store_true")
    a = ap.parse_args()
    original = [e for e in a.exp if e <= 8]
    extensions = set(a.exp) - set(original)
    if a.action in ["download", "all"]:
        download()
    if a.action in ["validate", "all"]:
        validate()
    if a.action == "index":
        build(a.systems, a.sources)
    if a.action in ["all", "run"]:
        for m in a.systems:
            if a.action == "all":
                build([m], a.sources)
            if original:
                run(a.mode, [m], a.sources, original)
    if original and a.action in ["all", "report"]:
        from .report import report

        report(a.mode)
    if extensions and a.action in ["all", "run", "report"]:
        from .extensions import execute

        for number in (9, 11, 12, 13, 14, 15, 16, 10):
            if number in extensions:
                execute(number, a)


if __name__ == "__main__":
    main()
