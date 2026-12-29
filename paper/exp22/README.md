# Experiment 22 · Feedback transfer

[Protocol and limitations](../ADAPTIVE.md) · [All metrics](summary.csv) · [Paired tests](paired.csv) · [Table](success.tex) · [Timing](latency.csv)

![Adaptive differences](comparison.png)

## External · MRR@10 (%) · 66 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top1 | 40.80 | 43.58 | 40.14 | 49.02
top2 | 41.05 | 44.80 | 40.14 | 48.51
top3 | 41.05 | 44.80 | 40.14 | 48.51
top5 | 41.05 | 44.80 | 40.14 | 48.51
all | 41.05 | 44.80 | 40.14 | 48.51
alone | 35.17 | 44.36 | 41.22 | 41.29
recent2 | 41.05 | 44.80 | 40.14 | 48.51
without_completeness | 41.05 | 44.59 | 40.14 | 48.51
without_similarity | 41.05 | 44.59 | 40.14 | 48.51
without_overlap | 39.16 | 45.71 | 40.40 | 47.75
without_dependency | 38.23 | 43.19 | 37.62 | 45.10
adaptive | 39.16 | 45.71 | 40.40 | 47.75
oracle | 48.45 | 57.80 | 50.78 | 54.71

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.
