# Experiment 26 · Adaptive history on all corrections

Both policies use the frozen rule extractor, Experiment 20 semantic fallback and raw request on abstention. Both score historical turns against that intent and retrieve with the original correction. Thresholds come from Experiment 21 development. This extends the previously studied test set.

Joint Success@10 (%) requires a gold hit and zero labelled stale hits.

Population | Policy | BM25 | E5 | BGE | Hybrid
---|---|---:|---:|---:|---:
all | adaptive | 26.55 | 31.80 | 34.06 | 32.20
all | top1 | 24.94 | 31.23 | 33.98 | 32.20
parsed | adaptive | 48.66 | 48.88 | 58.48 | 52.90
parsed | top1 | 49.11 | 49.11 | 59.15 | 54.02
unparsed | adaptive | 14.03 | 22.12 | 20.23 | 20.48
unparsed | top1 | 11.25 | 21.11 | 19.72 | 19.85

## Paired results on all 1,239 corrections

System | Difference (pp) | 95% interval (pp) | Holm p
---|---:|---:|---:
BM25 | +1.61 | +0.23 to +3.04 | 0.3102
E5 | +0.56 | -0.82 to +1.92 | 1.0000
BGE | +0.08 | -1.30 to +1.47 | 1.0000
HYBRID | +0.00 | -1.66 to +1.59 | 1.0000

![Paired differences and 95% cluster intervals](comparison.png)

The 791 originally unparsed cases include 237 accepted by semantic fallback and 554 abstentions. The other 448 were rule-parsed. Each population forms a Holm family across four systems and five outcomes. Inference uses 10,000 conversation-cluster resamples.

[Latency](latency.csv) covers warm online extraction, turn scoring, policy and indexed retrieval. Both arms run on the same 24 cases, four per source and parsing stratum, with result and embedding caches cleared. Loading and indexing are excluded. The balanced sample has different source weights from the test population.

Reproduce with the project interpreter and module research.exp26.
