# Experiment 23 · Method comparisons

[Protocol and limitations](../ADAPTIVE.md) · [All metrics](summary.csv) · [Paired tests](paired.csv) · [Table](success.tex) · [Timing](latency.csv)

![Adaptive differences](comparison.png)

## Test · Joint Success@10 (%) · 448 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top1 | 49.11 | 49.11 | 59.15 | 54.02
top2 | 49.11 | 48.44 | 56.47 | 53.12
all | 8.26 | 12.50 | 16.74 | 9.82
alone | 16.96 | 19.42 | 26.12 | 23.66
recent2 | 16.07 | 14.29 | 19.20 | 15.85
adaptive | 48.66 | 48.88 | 58.48 | 52.90
memory_proxy | 32.59 | 30.80 | 43.75 | 35.04
history_proxy | 41.74 | 41.52 | 51.56 | 45.98
esens_rules | 9.60 | 12.95 | 16.96 | 10.71

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.
