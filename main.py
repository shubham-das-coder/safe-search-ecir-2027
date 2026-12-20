"""Entry point for data preparation, diagnostics, retrieval and reporting."""
import argparse
import json
import logging
import random
from itertools import groupby

from common import ROOT, DATA, RESULT, checksum, digest, folder, rows, write


def prepare(ds, mode, cfg, encoder, stage):
    from preprocessing.download import fetch
    from preprocessing.queries import normalize
    from preprocessing.corpus import build
    from preprocessing.labels import annotate
    from preprocessing.analysis import analyze
    from experiments.design import cohorts, NOISE

    sources = cfg["sources"][ds]
    split = "validation" if ds=="topiocqa" else "test"
    output = DATA/mode/ds
    analysis = RESULT/mode/ds/"analysis"
    source = fetch(ds,sources[split])
    data = list(normalize(source,ds,split))
    logging.info("%s normalized %d %s turns", ds,len(data),split)
    if mode=="full":
        train = fetch(ds,sources["train"])
        write(output/"train.jsonl",normalize(train,ds,"train"))
    vectors = annotate(data,encoder,cfg)
    vectors[NOISE] = encoder.encode([NOISE])[0]
    plans = list(cohorts(data,vectors,cfg,encoder.tokenizer,mode!="full"))
    if not plans:
        raise ValueError("No eligible plans. Inspect the query source and judgments.")
    analyze(data,plans,analysis,cfg)
    ids = {p["qid"] for p in plans}
    selected = [x for x in data if mode=="full" or x["qid"] in ids]
    write(output/"labels.jsonl", (dict(qid=r["qid"],**r.pop("labels")) for r in selected))
    write(output/"queries.jsonl",selected)
    write(output/"conditions.jsonl",plans)
    logging.info("%s saved %d queries and %d pairs",ds,len(selected),len(plans))
    if stage=="analyze":
        return
    corpus = output/"passages.jsonl"
    manifest = output/"corpus.json"
    if mode == "pilot":
        docs = {}
        for record in rows(source):
            gold = record.get("Gold_passage")
            if not gold:
                continue
            key = str(gold["id"])
            doc = dict(doc_id=key, title=gold.get("title") or "", text=gold["text"])
            if docs.setdefault(key, doc) != doc:
                raise ValueError(f"Conflicting passages for {key}")
        if not docs or any(i not in docs for q in selected for i in q["relevant_ids"]):
            raise ValueError("Missing validation passages")
        write(corpus, docs.values())
        write(manifest,dict(key=checksum(source),sha256=checksum(corpus),source="TopiOCQA validation Gold_passage only",
                            reduced=True,documents=len(docs)))
        return corpus, plans, {x["qid"]:x["relevant_ids"] for x in selected}
    signature = digest([sources["corpus"],mode,checksum(output/"queries.jsonl"),cfg["distractors"],cfg["seed"]])
    if not corpus.exists() or not manifest.exists() or json.loads(manifest.read_text())["key"]!=signature:
        raw = fetch(ds,sources["corpus"])
        build(raw,corpus,selected,cfg,mode=="sample")
        write(manifest,dict(key=signature,sha256=checksum(corpus),source=sources["corpus"],
                            reduced=mode=="sample"))
    logging.info("%s corpus ready",ds)
    return corpus, plans, {x["qid"]:x["relevant_ids"] for x in selected}


def run(ds, args, cfg, encoder):
    from retrievers.search import Search
    from evaluation.metrics import compare, score, KEYS
    from evaluation.statistics import summarize

    prepared = prepare(ds,args.version,cfg,encoder,args.stage)
    if args.stage!="run":
        return
    corpus, plans, refs = prepared
    meta = json.loads((corpus.parent/"corpus.json").read_text())
    root = ROOT/"indices"/args.version/ds/digest([meta["sha256"],cfg["models"],cfg["max_tokens"]])[:16]
    engine = Search(corpus,root,cfg,encoder)
    output = RESULT/args.version/ds
    run_key = digest([meta,cfg,checksum(corpus.parent/"conditions.jsonl"),encoder.revision])
    marker = output/"run.json"
    if marker.exists() and json.loads(marker.read_text())["key"]!=run_key:
        raise RuntimeError(f"Archive {output} before combining a different configuration")
    write(marker,dict(key=run_key,corpus=meta,config=cfg))
    key = lambda p:(p["exp"],p["condition"],p["source"])
    for model in args.models:
        for exp in args.experiments:
            subset = [p for p in plans if p["exp"]==exp]
            if not subset:
                logging.info("%s exp%02d no eligible pairs",ds,exp)
                continue
            out = output/folder(exp)
            logging.info("%s %s exp%02d",ds,model,exp)
            if exp==5:
                controls = [p for p in subset if p["condition"]=="clean"]
                base = engine.query(model,sorted({p[k] for p in controls for k in ("baseline","harmful")}))
                def damaged(p):
                    a,b = [score(base[p[k]],refs[p["qid"]]) for k in ("baseline","harmful")]
                    return any(a[k]>b[k] for k in KEYS)
                if not any(map(damaged,controls)):
                    logging.info("%s %s mitigation skipped, no observed damage",ds,model)
                    write(out/f"{ds}_{model}_exp05_gate.json",dict(observed_damage=False))
                    continue
            texts = sorted({p[k] for p in subset for k in ("baseline","modified","harmful") if p[k]})
            rankings = engine.query(model,texts)
            revisions = {k:v.revision for k,v in engine.encoders.items()}
            write(out/f"{ds}_{model}_config.json",dict(config=cfg,version=args.version,
                  revisions=revisions,corpus=meta,run_key=run_key))
            for (_,condition,source),batch in groupby(sorted(subset,key=key),key):
                prefix = f"{ds}_{model}_exp{exp:02}_{condition}_{source}"
                info = dict(version=args.version,dataset=ds,model=model,exp=exp,condition=condition,source=source)
                results = [compare(p,rankings,refs[p["qid"]]) for p in batch]
                write(out/(prefix+"_query_results.jsonl"),(info|x for x in results))
                write(out/(prefix+"_metrics.csv"),(info|x for x in summarize(results,cfg)))
                logging.info("%s n=%d",prefix,len(results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=["analyze","prepare","run","report"])
    parser.add_argument("--config",type=str,default=str(ROOT/"configurations/default.json"))
    parser.add_argument("--version",choices=["pilot","sample","full"],default="sample",
                        help="pilot uses only embedded TopiOCQA validation passages")
    parser.add_argument("--datasets",nargs="+",choices=["topiocqa","qrecc"],default=["topiocqa","qrecc"])
    models = ["bm25","e5small","e5base","rrf"]
    parser.add_argument("--models",nargs="+",choices=models,default=models)
    parser.add_argument("--experiments",type=int,nargs="+",choices=range(1,6),default=list(range(1,6)))
    args = parser.parse_args()
    if args.version == "pilot":
        if "topiocqa" not in args.datasets:
            parser.error("Pilot requires TopiOCQA validation passages")
        args.datasets = ["topiocqa"]
    (ROOT/"logs").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(message)s",
                        handlers=[logging.FileHandler(ROOT/"logs/run.log",encoding="utf8"),logging.StreamHandler()])
    for sub in ("tables","plots","statistical_tests"):
        (RESULT/"combined"/sub).mkdir(exist_ok=True,parents=True)
    from plots.charts import combined
    if args.stage!="report":
        import torch
        import numpy as np
        from retrievers.dense import Encoder
        with open(args.config,encoding="utf8") as f:
            cfg = json.load(f)
        if args.version == "pilot":
            cfg.update(sample_size=min(25,cfg["sample_size"]),distractors=0)
        random.seed(cfg["seed"])
        np.random.seed(cfg["seed"])
        torch.manual_seed(cfg["seed"])
        if not 1 <= cfg["short_max"] < cfg["medium_max"] or not 8 <= cfg["max_tokens"] <= 512:
            parser.error("Invalid question buckets or E5 token limit")
        encoder = Encoder(cfg,"e5small")
        for ds in args.datasets:
            run(ds,args,cfg,encoder)
    if args.stage in ("run","report"):
        combined()
    logging.info("Finished %s",args.stage)


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        logging.error("Stopped %s",str(exc).replace("\n"," ")[:250])
        raise
