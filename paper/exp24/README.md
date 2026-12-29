# Experiment 24 · Frozen evaluation

[Protocol and limitations](../ADAPTIVE.md) · [All metrics](summary.csv) · [Paired tests](paired.csv) · [Table](success.tex) · [Timing](latency.csv)

![Adaptive differences](comparison.png)

## Development · Joint Success@10 (%) · 250 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top2 | 59.60 | 45.20 | 66.40 | 62.00
all | 2.40 | 1.60 | 4.80 | 3.20
recent2 | 9.20 | 6.40 | 12.40 | 9.60
alone | 21.60 | 27.20 | 32.80 | 32.40
top1 | 56.40 | 48.40 | 68.00 | 60.00
adaptive | 59.60 | 49.20 | 70.80 | 64.40

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.

## Test · Joint Success@10 (%) · 448 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top1 | 49.11 | 49.11 | 59.15 | 54.02
top2 | 49.11 | 48.44 | 56.47 | 53.12
all | 8.26 | 12.50 | 16.74 | 9.82
alone | 16.96 | 19.42 | 26.12 | 23.66
recent2 | 16.07 | 14.29 | 19.20 | 15.85
adaptive | 48.66 | 48.88 | 58.48 | 52.90

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.

## Unseen · MRR@10 (%) · 67 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top1 | 53.51 | 58.50 | 52.57 | 63.86
top2 | 55.13 | 58.25 | 51.98 | 64.10
all | 55.13 | 58.12 | 51.98 | 64.10
alone | 28.28 | 43.44 | 44.19 | 42.60
recent2 | 55.13 | 58.25 | 51.98 | 64.10
adaptive | 52.52 | 58.50 | 50.98 | 64.15

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.
