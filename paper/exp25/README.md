# Experiment 25 · Failure analysis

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

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.

## Train · Joint Success@10 (%) · 73 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top1 | 26.03 | 34.25 | 30.14 | 30.14
top2 | 20.55 | 27.40 | 26.03 | 28.77
all | 5.48 | 2.74 | 5.48 | 2.74
alone | 9.59 | 28.77 | 32.88 | 17.81
recent2 | 5.48 | 5.48 | 2.74 | 5.48
adaptive | 27.40 | 35.62 | 30.14 | 30.14

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.

## External · MRR@10 (%) · 66 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top1 | 40.80 | 43.58 | 40.14 | 49.02
top2 | 41.05 | 44.80 | 40.14 | 48.51
all | 41.05 | 44.80 | 40.14 | 48.51
alone | 35.17 | 44.36 | 41.22 | 41.29
recent2 | 41.05 | 44.80 | 40.14 | 48.51
adaptive | 39.16 | 45.71 | 40.40 | 47.75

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

## Replication outcomes

![Breakdown of adaptive retrieval](outcomes.png)

[Matched comparisons](replication.csv) · [Failure strata](failures.csv) · [Outcome table](outcomes.tex)

Neither means no labelled gold or stale hit. Missing gold includes both neither and stale only. See the consolidated analysis for alternative-budget rescues.
