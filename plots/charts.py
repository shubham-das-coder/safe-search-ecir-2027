import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common import RESULT, write

plt.rcParams.update({"pdf.fonttype":42, "font.size":9, "axes.spines.top":False,
                     "axes.spines.right":False, "savefig.bbox":"tight"})


def save(fig, path):
    path.parent.mkdir(parents=True,exist_ok=True)
    for ext in ("png","pdf"):
        fig.savefig(path.with_suffix("."+ext), dpi=300)
    plt.close(fig)


def distributions(counts, output):
    for name, series in counts.items():
        if not series:
            continue
        fig, ax = plt.subplots(figsize=(7,3))
        keys = sorted(series)
        ax.bar(keys, [series[k] for k in keys], color="#197278")
        ax.set(xlabel=name.replace("_"," "), ylabel="Count")
        ax.tick_params(axis="x",labelrotation=35)
        save(fig,output/name)


def combined():
    root = RESULT/"combined"
    files = sorted(RESULT.glob("*/*/exp*/*_metrics.csv"))
    if not files:
        return
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    for i, group in df.groupby("exp"):
        name = f"combined_exp{i:02}_comparison.csv"
        group.to_csv(root/"tables"/name,index=False)
        group[["version","dataset","model","condition","source","metric","contrast","n",
               "conversations","damage","dz","ci_low","ci_high","significant"]].to_csv(
               root/"statistical_tests"/name,index=False)
        for (mode, ds, source), part in group.groupby(["version","dataset","source"]):
            part = part[part.contrast=="baseline_vs_modified"]
            if part.empty:
                continue
            for metric, v in part.groupby("metric"):
                table = v.pivot(index="condition",columns="model",values="damage")
                if i==2:
                    table = table.loc[sorted(table.index,key=lambda k:(k.rsplit("_",1)[0],
                                  int(k.split("_")[-1]) if k.split("_")[-1].isdigit() else 99))]
                path = root/"plots"/f"exp{i:02}"/f"{mode}_{ds}_{source}_{metric}"
                for kind in ("bar","line","heatmap"):
                    fig,ax = plt.subplots(figsize=(max(6,len(table)*.45),4))
                    if kind=="heatmap":
                        limit = max(abs(table).max().max(),.001)
                        im = ax.imshow(table.T,aspect="auto",cmap="RdBu_r",vmin=-limit,vmax=limit)
                        ax.set_yticks(range(len(table.columns)),table.columns)
                        fig.colorbar(im,ax=ax,label="Damage")
                    else:
                        table.plot(kind=kind,ax=ax,**({"marker":"o"} if kind=="line" else {}))
                        ax.axhline(0,color="black",lw=.6)
                        ax.set_ylabel("Mean paired damage")
                    ax.set_xticks(range(len(table)),table.index,rotation=50,ha="right")
                    ax.set_title(f"{ds} · {mode} · {source} · {metric}")
                    save(fig,path.with_name(path.name+"_"+kind))
    report(df[df.version=="sample"])
    report(df[df.version=="pilot"], "pilot")


def report(df, version="sample"):
    if df.empty:
        return
    import json
    lines = ["# When Does Conversational History Hurt Information Retrieval?",
             "", "Preliminary sample results from fixed reduced collections. Coverage reflects completed runs only."]
    if version == "pilot":
        lines[2] = ("Pilot on embedded TopiOCQA validation passages only, up to 25 turns per condition. "
                    "No external distractors. Scores cannot be compared with full-corpus retrieval.")
    for ds, data in df.groupby("dataset"):
        directory = RESULT/version/ds/"analysis"
        s = json.loads((directory/"statistics.json").read_text())[0]
        lines.extend(["",f"## {ds}",f'{s["scorable"]} of {s["queries"]} turns have judgments across '
                      f'{s["conversations"]} conversations. See eligibility.csv for condition counts.',
                      ""])
        for i in range(1,6):
            block = data[(data.exp==i)&(data.contrast=="baseline_vs_modified")]
            if block.empty:
                lines.append(f"- Experiment {i} has no completed comparisons.")
                continue
            sig = block[block.significant==True]
            lines.append(f"- Experiment {i} has {len(block)} contrasts, {sum(block.damage>0)} with "
                         f"positive mean damage and {len(sig)} with intervals excluding zero.")
            for x in sig.itertuples():
                lines.append(f"  - {x.model} {x.source} {x.condition} {x.metric} "
                             f"Δ {x.damage:.4f} [{x.ci_low:.4f}, {x.ci_high:.4f}], n={x.n}")
    lines.extend(["","## Interpretation",
        "Positive damage means the second condition scored lower. Gender comparisons are directional.",
        "Intervals are exploratory and unadjusted for multiple comparisons. Repeated turns share a bootstrap cluster.",
        "Review inferred transitions, dependency and synthetic controls manually. Compare against the full corpus "
        "and replicate across datasets before drawing conclusions. Inspect recovery only where initial damage was positive."])
    path = RESULT/"pilot"/"report.md" if version=="pilot" else RESULT.parent/"preliminary_analysis_report.md"
    path.write_text("\n".join(lines)+"\n",encoding="utf8")
