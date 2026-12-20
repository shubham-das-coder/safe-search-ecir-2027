"""Run all history experiments and publish linked offline reports."""
import argparse
import csv
import json
from html import escape
from pathlib import Path

from common import DATA, ROOT, rows
from evaluation.study import load_run, summarize
from rag import DEFAULT_THRESHOLD, evaluate, STUDY_MODES, THRESHOLDS, LLM

OUTPUT = ROOT/"results"
MODELS = ("bm25", "e5small", "e5base", "rrf")
TITLES = dict(overview="History vs question alone", length="Number of prior questions",
              length_by_topic="History length by topic", contrasts="Direct comparisons",
              windows="Same questions with different history limits", mitigation="Filtering vs all history",
              prior_changes="Earlier topic changes (3 includes 3 or more)", turn="Original turn number",
              thresholds="Adaptive thresholds vs all history", detector="Topic detector on annotated turns",
              questions="Individual questions and MRR@10")
STYLE = """<style>
body{font:16px/1.5 system-ui;color:#182e41;max-width:1140px;margin:36px auto;padding:0 18px}
h1,h2{line-height:1.2}h2{margin-top:36px}a{color:#00655e}small{font-weight:400}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:6px;border-bottom:1px solid #dde5e9}th{background:#edf4f5}
td:first-child,th:first-child{text-align:left}.warn{background:#fff1d3;padding:14px}
.row{display:grid;grid-template-columns:190px 1fr 72px;align-items:center}
.track{background:linear-gradient(90deg,#f3f6f8 49.8%,#738493 50%,#f3f6f8 50.2%)}
.bar{height:13px}.scroll{overflow:auto}nav a{display:inline-block;margin-right:16px}
</style>"""


def save(path, body):
    temp = path.with_suffix(".tmp")
    temp.write_text(body, encoding="utf8")
    temp.replace(path)


def csv_table(path, data):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        for row in data:
            writer.writerow({k:round(v, 8) if isinstance(v,float) else v for k,v in row.items()})


def display(v):
    if v is None:
        return "—"
    return f"{v:.4f}" if isinstance(v,float) else escape(str(v))


def table(data, links=None):
    header = "".join(f"<th>{k.replace('_',' ')}</th>" for k in data[0])
    body = ""
    for i, r in enumerate(data):
        values = [display(v) for v in r.values()]
        if links:
            values[-1] = f'<a href="{links[i]}">Open report</a>'
        body += "<tr>"+"".join(f"<td>{v}</td>" for v in values)+"</tr>"
    return f'<div class="scroll"><table><tr>{header}</tr>{body}</table></div>'


def chart(data):
    scale = max(.001, max(abs(r["delta"]) for r in data))
    html = ""
    for r in data:
        x = r["delta"]
        width = 50*abs(x)/scale
        start, color = (50-width,"#b84824") if x<0 else (50,"#087970")
        html += (f'<div class="row"><span>{r["group"]}</span><div class="track">'
                 f'<div class="bar" style="margin-left:{start}%;width:{width}%;background:{color}">'
                 f'</div></div><b>{x:+.4f}</b></div>')
    return html


def publish(path, limited=False):
    first = next(rows(path))
    ds = first["dataset"]
    source = DATA/ds/(first["split"]+".jsonl")
    qs = load_run(path, source, STUDY_MODES)
    tables = summarize(qs, THRESHOLDS if ds=="topiocqa" else ())
    scope = "preview" if first["collection"]!="passages" else "limited" if limited else "full"
    task = "rag" if first["llm"] else "retrieval"
    model = first["retriever"]
    out = OUTPUT/"reports"/scope/ds/model/task/path.stem.split("-")[-1]
    out.mkdir(parents=True, exist_ok=True)
    labels = "annotated" if ds=="topiocqa" else "predicted"
    title = f"{ds} · {model} · {task} · {scope}"
    html = [f'<!doctype html><meta charset="utf-8"><title>{title}</title>{STYLE}',
            '<a href="../../../../../../index.html">All experiments</a>', f"<h1>{title}</h1>",
            f"<p>{len(qs):,} questions · {len(set(q['cid'] for q in qs.values()))} conversations · "
            f"{labels} topics · threshold {first['threshold']} · top {first['top_k']} evidence passages</p>"]
    if scope!="full":
        html.append('<p class="warn">Software check only. This run uses a partial collection or sample.</p>')
    if ds=="qrecc":
        html.append('<p class="warn">E5-small predicts topic changes between observed questions. '
                    'Turn numbers can skip. The same encoder guides filtering, so this is exploratory.</p>')
    if first["llm"]:
        html.append(f'<h2>Answer quality · {escape(first["llm"])}</h2>'
                    '<p>Token F1 measures word overlap with reference answers. '
                    'The generator always sees up to three earlier questions.</p>')
        generation = [r for r in tables["overview"] if r["metric"]=="token_f1" and r["group"]=="overall"]
        if generation:
            html.append(table(generation))
    html.append("""<p>Delta = mode mean minus baseline mean. Negative values mean worse scores.
    Harm % counts questions with a lower score. Tables show MRR@10. Open each CSV for all metrics.
    Recent uses three questions. Length counts earlier observed questions.</p>
    <p>Direct comparisons use the all-history effect. Short means 1–3 and long means 7+.
    Interaction = (change − same) for long histories minus (change − same) for short histories.
    A negative estimate indicates a larger relative penalty in long histories.
    Intervals use 10,000 conversation bootstrap draws, unadjusted for multiple comparisons.
    A dash means missing data or too few conversations. Small groups are unreliable.
    These comparisons measure associations.</p>""")
    html.append('<nav>'+''.join(f'<a href="#{key}">{title}</a>' for key,title in TITLES.items()
                               if key in tables)+'</nav>')
    for key, heading in TITLES.items():
        if key not in tables:
            if key=="windows":
                html.append("<p>No questions with at least ten prior questions for the window comparison.</p>")
            continue
        data = tables[key]
        csv_table(out/(key+".csv"), data)
        html.append(f'<h2 id="{key}">{heading} <small><a href="{key}.csv">CSV</a></small></h2>')
        if key=="questions":
            continue
        shown = [r for r in data if r.get("metric","mrr10")=="mrr10"]
        if key in ("length","length_by_topic","turn","prior_changes"):
            html.append(chart(shown))
        if key=="windows":
            html.append("<p>Only questions with at least ten prior questions enter this matched comparison.</p>")
        html.append(table(shown))
    raw = "../../../../../../" + path.relative_to(OUTPUT).as_posix()
    html.append(f'<p><a href="{raw}">Raw rankings and predictions</a></p>')
    save(out/"index.html", "".join(html))
    summary = dict(dataset=ds, model=model, scope=scope, task=task, questions=len(qs), topics=labels,
                   threshold=first["threshold"], run=out.name)
    for r in tables["overview"]:
        if r["mode"]=="all" and r["metric"]=="mrr10":
            summary[r["group"]]=r["delta"]
    save(out/"run.json", json.dumps(summary))
    refresh()
    print(out/"index.html", flush=True)


def refresh():
    items = []
    links = []
    for path in sorted((OUTPUT/"reports").glob("*/*/*/*/*/run.json")):
        meta = json.loads(path.read_text(encoding="utf8"))
        row = {k:meta.get(k) for k in ("dataset","model","scope","task","questions","topics",
                                        "threshold","overall","same","change","run")}
        link = path.with_name("index.html").relative_to(OUTPUT).as_posix()
        links.append(link)
        items.append(row)
    if items:
        csv_table(OUTPUT/"comparison.csv", items)
        save(OUTPUT/"index.html", '<!doctype html><meta charset="utf-8"><title>History experiments</title>'+
             STYLE+'<h1>Conversation history experiments</h1><p>MRR@10 with all history minus question alone. '
             'Negative means worse. Compare models only on the same questions and collection. '
             'Preview and limited runs are software checks.</p><a href="comparison.csv">Comparison CSV</a>'+
             table(items, links)+'<h2>How to read each report</h2>'
             '<p>Start with <b>History length by topic</b> to see where the scores fall. '
             'Use <b>Direct comparisons</b> to check uncertainty and <b>Same questions</b> '
             'to compare history limits. Each section links to its CSV.</p>')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", choices=("both","topiocqa","qrecc"), default="both")
    p.add_argument("--model", choices=(*MODELS,"all"), default="bm25")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--limit", type=int)
    p.add_argument("--retrieval-only", action="store_true")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    args = p.parse_args()
    if not -1 <= args.threshold <= 1 or (args.limit is not None and args.limit < 1):
        p.error("Use a threshold in [-1,1] and a positive limit.")
    datasets = ("qrecc","topiocqa") if args.dataset=="both" else (args.dataset,)
    for ds in datasets:
        file = DATA/ds/("passages_preview.jsonl" if args.preview else "passages.jsonl")
        if not file.exists():
            p.error(f"Missing {file}. Prepare the collection or run --preview.")
    for model in MODELS if args.model=="all" else (args.model,):
        for ds in datasets:
            opts = argparse.Namespace(**vars(args))
            opts.dataset, opts.model = ds, model
            opts.modes, opts.qid, opts.llm = STUDY_MODES, None, LLM
            opts.top_k = 2 if args.preview else 3
            publish(evaluate(opts), limited=bool(args.limit))


if __name__=="__main__":
    main()
