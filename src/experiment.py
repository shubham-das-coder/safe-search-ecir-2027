import contextlib
import datetime
import json
import shutil
import sqlite3

from .controls import CONDITIONS, identify, intervene, compare
from .analysis import analyze
from .answers import answer_inputs, answer_stage, create_answers
from .common import METHODS, ROOT, TIERS, C, R, digest, read, save
from .data import PROOF
from .download import sha
from .inference import Engine, doctor, settings
from .preprocessing import select
from .prompting import prompts
from .retrieval import Index, build
from .validation import validate


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def plan(mode, cfg, methods, limit=None):
    report = validate()
    if report["issues"]:
        raise ValueError("review validation report")
    p = build()
    from .common import D, rows

    selected = (
        [
            r
            for r in rows(D / "dev.jsonl")
            if not cfg.get("tier") or r["tier"] == cfg["tier"]
        ][:limit]
        if mode == "run"
        else select(mode, set(read(p / "ids.json")), cfg.get("all_test_tiers", False))
    )
    split = "test" if mode == "full" else "dev"
    if not selected:
        raise ValueError("empty cohort")
    m = dict(
        mode=mode,
        split=split,
        selected=[r["query_id"] for r in selected],
        methods=methods,
        seed=42,
        bootstrap=2000,
        tiers=list(dict.fromkeys(r["tier"] for r in selected))
        if mode == "run"
        else TIERS,
        row_limit=limit,
        sampling="sorted IDs, seeded shuffle for dev, pilot joint Follow-up then Correction, full census excluding dev conversations",
        preprocessing="drop oldest complete QA jointly, recent last two, JSON question/answer only",
        model=settings(cfg),
        retrieval=read(p / "index.json"),
        dataset=read(PROOF),
        source={f.name: sha(f) for f in sorted((ROOT / "src").glob("*.py"))},
    )
    from collections import Counter

    all_counts = Counter(r["tier"] for r in rows(D / (split + ".jsonl")))
    picked = Counter(r["tier"] for r in selected)
    m["cohort"] = {
        tier: dict(total=n, selected=picked[tier], not_selected=n - picked[tier])
        for tier, n in all_counts.items()
    }
    if mode == "run":
        m["sampling"] = "Development file order, all tiers, optional prefix"
    if cfg.get("all_test_tiers") and mode in ("pilot", "full"):
        m["tiers"] = sorted(all_counts)
    if mode == "full" and cfg.get("all_test_tiers"):
        m["sampling"] = "All test questions across all tiers, sorted by query ID"
    if mode == "dev200":
        m["sampling"] = (
            "Sorted IDs shuffled with seed 42, jointly judged dev queries only, 69 Follow-up, 87 Correction, 22 Return-1 and 22 Return-2+"
        )
    return m, p, selected


def freeze(cfg, pilot, reviewed):
    if not reviewed or not pilot or not (pilot / "COMPLETE").exists():
        raise ValueError("supply --reviewed and --run completed pilot")
    old = read(pilot / "manifest.json")
    if old["mode"] != "pilot" or old["methods"] != METHODS:
        raise ValueError("review a five-method development pilot")
    m, _, _ = plan("full", cfg, METHODS)
    for k in (
        "model",
        "dataset",
        "retrieval",
        "source",
        "seed",
        "bootstrap",
        "tiers",
        "preprocessing",
    ):
        if old[k] != m[k]:
            raise ValueError("pilot mismatch " + k)
    f = R / ("freeze_" + digest(m) + ".json")
    with f.open("x") as out:
        json.dump(dict(plan=m, pilot=pilot.name, reviewed=True), out, indent=2)
    print(f)


def cache_key(cfg, ids):
    return digest([cfg, ids])


def execute(args, cfg):
    mode = args.command
    methods = [args.method] if args.method else METHODS
    if mode == "full" and (not args.frozen or methods != METHODS):
        raise ValueError("full requires --frozen and all methods")
    m, p, selected = plan(mode, cfg, methods, getattr(args, "rows", None))
    if mode == "full":
        frozen = read(args.frozen)
        if (
            frozen["plan"] != m
            or not frozen["reviewed"]
            or args.frozen.name != "freeze_" + digest(m) + ".json"
        ):
            raise ValueError("freeze mismatch")
    run = (
        args.resume
        or R
        / f"convrevise_{m['split']}_{mode}_bm25_{cfg['model'].split('/')[-1]}{cfg.get('label', '')}_seed42_{stamp()}"
    )
    if args.resume:
        if (run / "COMPLETE").exists() or read(run / "manifest.json") != m:
            raise ValueError("completed or incompatible run")
    else:
        run.mkdir()
        save(run / "manifest.json", m)
        save(run / "hardware.json", doctor())
        for f in ("validation_report.json", "dataset_statistics.json"):
            shutil.copyfile(R / f, run / f)
        if mode == "full":
            shutil.copyfile(args.frozen, run / "freeze.json")

    def log(msg):
        print(msg, flush=True)
        with (run / "execution.log").open("a", encoding="utf8") as f:
            print(stamp(), msg, file=f)

    log(str(run))
    idx = Index(p)
    api = cfg.get("backend") == "ida"
    if api:
        from .api import Engine as ApiEngine

        engine = ApiEngine(m["model"])
    else:
        engine = Engine(m["model"])
    masks = {}
    extract = cfg.get("counterfactual") or "contrastive" in methods
    if api:
        want = rewrite_requests(engine, methods, [selected], extract)
        engine.prefetch(want, "original_rewrites", log)
    if extract:
        masks = topics(run, selected, engine)
    if api and cfg.get("counterfactual"):
        variants = [
            [intervene(r, masks[r["query_id"]]["groups"], name) for r in selected]
            for name in CONDITIONS
        ]
        want = rewrite_requests(engine, methods, variants, "contrastive" in methods)
        engine.prefetch(want, "variant_rewrites", log)
    # Retrieve for every condition first, so that all answers fit in one API batch.
    stages = []
    for name in ("original", *(CONDITIONS if cfg.get("counterfactual") else ())):
        path = run if name == "original" else run / name
        if (path / "STAGE_COMPLETE").exists():
            continue
        path.mkdir(exist_ok=True)
        log(name)
        if name == "original":
            cohort = selected
            groups = masks
        else:
            cohort = [
                intervene(r, masks[r["query_id"]]["groups"], name) for r in selected
            ]
            save(path / "manifest.json", dict(m, condition=name))
            # Recompute negatives from only the remaining dialogue.
            groups = topics(path, cohort, engine) if "contrastive" in methods else {}
        save(path / "inputs.jsonl", cohort, True)
        retrieve_condition(path, cfg, methods, cohort, idx, engine, groups, log)
        stages.append((name, path, cohort))
    if api:
        want = answer_requests(engine, stages)
        engine.prefetch(want, "answers", log)
    for name, path, cohort in stages:
        log(name + " answers")
        answer_condition(path, cohort, engine, log)
        (path / "STAGE_COMPLETE").touch()
    if cfg.get("counterfactual"):
        compare(run, run)
    log("complete")
    (run / "COMPLETE").touch(exist_ok=False)


def rewrite_requests(engine, methods, cohorts, extract):
    """Topic extraction and rewriting requests of these cohorts, without sending them."""
    from .api import Collector

    out = Collector(engine)
    names = {"correction_aware" if m == "contrastive" else m for m in methods}
    for row in (r for cohort in cohorts for r in cohort):
        if extract:
            identify(row, out)
        for method in sorted(names - {"raw_query"}):
            try:
                ids, _ = prompts(row, method, engine.tokenizer)
            except ValueError:
                continue
            out.generate([(ids, "")])
    return out.wanted


def answer_requests(engine, stages):
    wanted = []
    for _, path, cohort in stages:
        with contextlib.closing(sqlite3.connect(path / "checkpoint.sqlite")) as state:
            create_answers(state)
            wanted += [
                (ids, engine.cfg["answer_tokens"])
                for *_, hits, ids, _, _ in answer_inputs(path, state, cohort, engine)
                if hits
            ]
    return wanted


def topics(path, selected, engine):
    result = {}
    with sqlite3.connect(path / "checkpoint.sqlite") as db:
        db.execute("CREATE TABLE IF NOT EXISTS topics(q TEXT PRIMARY KEY, result TEXT)")
        for row in selected:
            q = row["query_id"]
            found = db.execute("SELECT result FROM topics WHERE q=?", (q,)).fetchone()
            if found:
                result[q] = json.loads(found[0])
            else:
                result[q] = identify(row, engine)
                db.execute(
                    "INSERT INTO topics VALUES (?,?)", (q, json.dumps(result[q]))
                )
                db.commit()
    db.close()
    save(path / "topics.json", result)
    return result


def retrieve_condition(run, cfg, methods, selected, idx, engine, groups, log):
    cache = sqlite3.connect(C / "rewrite.sqlite")
    state = sqlite3.connect(run / "checkpoint.sqlite")
    cache.execute("CREATE TABLE IF NOT EXISTS cache (k TEXT PRIMARY KEY,value TEXT)")
    state.execute(
        "CREATE TABLE IF NOT EXISTS done (method TEXT,q TEXT,g TEXT,h TEXT,PRIMARY KEY(method,q))"
    )

    for method in methods:
        pending = []

        def flush():
            if not pending:
                return
            generated = engine.generate([(ids, q) for ids, q, *_ in pending])
            with cache:
                for (_, _, key, *_), v in zip(pending, generated):
                    cache.execute(
                        "INSERT OR REPLACE INTO cache VALUES (?,?)",
                        (key, json.dumps(v)),
                    )
            for (_, _, _, meta), v in zip(pending, generated):
                finish(meta, v)
            pending.clear()

        def finish(meta, v):
            if method == "contrastive":
                info = groups[meta["query_id"]]
                negatives = [g["topic"] for g in info["groups"]]
                meta.update(negatives=negatives, negative_error=info["error"])
                hits = idx.search(v["query"], negatives, cfg["penalty"])
            else:
                hits = idx.search(v["query"])
            g = dict(**meta, **v)
            with state:
                state.execute(
                    "INSERT INTO done VALUES (?,?,?,?)",
                    (
                        method,
                        meta["query_id"],
                        json.dumps(g),
                        json.dumps(
                            dict(method=method, query_id=meta["query_id"], hits=hits)
                        ),
                    ),
                )

        # Group similar lengths to limit the cost of left padding.
        for row in sorted(
            selected,
            key=lambda r: len(
                json.dumps(
                    r["history"][-2:] if method == "recent_history" else r["history"]
                )
            ),
        ):
            qid = row["query_id"]
            if state.execute(
                "SELECT 1 FROM done WHERE method=? AND q=?", (method, qid)
            ).fetchone():
                continue
            question = row["current_question"]
            meta = dict(method=method, query_id=qid)
            if method == "raw_query":
                finish(meta, dict(query=question, fallback=None))
                continue

            try:
                ids, n = prompts(
                    row,
                    "correction_aware" if method == "contrastive" else method,
                    engine.tokenizer,
                )
            except ValueError as exc:
                finish(meta, dict(query=question, fallback=str(exc)))
                continue
            key = cache_key(engine.cfg, ids)
            meta.update(prompt_hash=digest(ids), retained=n, input_tokens=len(ids))
            found = cache.execute(
                "SELECT value FROM cache WHERE k=?", (key,)
            ).fetchone()
            if found:
                finish(meta, json.loads(found[0]))
            else:
                pending.append((ids, question, key, meta))
                if len(pending) >= cfg["batch_size"]:
                    flush()
        flush()
        log(method + " complete")
    for col, name in [("g", "generated_queries"), ("h", "retrieval_results")]:
        save(
            run / (name + ".jsonl"),
            (
                json.loads(v)
                for (v,) in state.execute("SELECT " + col + " FROM done ORDER BY rowid")
            ),
            True,
        )
    cache.close()
    state.close()


def answer_condition(run, selected, engine, log):
    state = sqlite3.connect(run / "checkpoint.sqlite")
    answer_stage(run, state, selected, engine, log)
    state.close()
    analyze(run, run)
