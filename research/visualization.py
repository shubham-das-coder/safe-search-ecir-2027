import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np


def plots(path, summary, tests):
    plt.rcParams.update(
        {
            "font.size": 9,
            "pdf.fonttype": 42,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    def finish(name, fig):
        for ext in ["pdf", "png"]:
            fig.savefig(path / (name + "." + ext), dpi=300, bbox_inches="tight")
        plt.close(fig)

    rows = [r for r in summary if r["group"] == "pooled"]
    if rows:
        labels = ["mrr10", "hit10", "recall100", "exposure10", "stale_hit10"]
        mat = np.array([[r.get(k) for k in labels] for r in rows], float)
        fig, ax = plt.subplots(figsize=(6, max(2, len(rows) * 0.26)))
        img = ax.imshow(mat, aspect="auto", cmap="Blues", vmin=0, vmax=1)
        ax.set_xticks(range(len(labels)), labels, rotation=25, ha="right")
        ax.set_yticks(
            range(len(rows)), [r["system"] + " / " + r["variant"] for r in rows]
        )
        for (i, j), v in np.ndenumerate(mat):
            if np.isfinite(v):
                ax.text(
                    j,
                    i,
                    f"{v:.3f}",
                    ha="center",
                    va="center",
                    color="white" if v > 0.6 else "#162b46",
                )
        fig.colorbar(img, ax=ax, shrink=0.6)
        finish("heatmap", fig)
    rows = [r for r in tests if r["metric"] == "exposure10" and r["low"] != None]
    if rows:
        fig, ax = plt.subplots(figsize=(5, max(1.6, 0.3 * len(rows))))
        ax.axvline(0, color="#8894a2", ls="--")
        for i, r in enumerate(rows):
            ax.plot([r["low"], r["high"]], [i, i], color="#166e7a")
            ax.scatter(r["delta"], i, color="#9c3915", s=18, zorder=3)
        ax.set_yticks(
            range(len(rows)), [r["system"] + " / " + r["contrast"] for r in rows]
        )
        ax.set_xlabel("Difference in stale exposure at 10 (95% cluster CI)")
        finish("intervals", fig)
