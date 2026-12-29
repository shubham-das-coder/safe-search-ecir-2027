# Experiment 21 · Adaptive depth

[Protocol and limitations](../ADAPTIVE.md) · [All metrics](summary.csv) · [Paired tests](paired.csv) · [Table](success.tex) · [Timing](latency.csv)

![Adaptive differences](comparison.png)

## Development · Joint Success@10 (%) · 250 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top2 | 59.60 | 45.20 | 66.40 | 62.00
all | 2.40 | 1.60 | 4.80 | 3.20
recent2 | 9.20 | 6.40 | 12.40 | 9.60
alone | 21.60 | 27.20 | 32.80 | 32.40
intent_only | 40.80 | 45.60 | 46.40 | 51.20
top1 | 56.40 | 48.40 | 68.00 | 60.00
without_completeness | 60.00 | 45.60 | 67.20 | 62.00
without_similarity | 58.40 | 46.00 | 67.60 | 62.40
without_overlap | 57.60 | 46.40 | 68.00 | 62.40
without_dependency | 52.40 | 45.60 | 64.40 | 55.60
adaptive | 59.60 | 49.20 | 70.80 | 64.40
oracle | 71.20 | 58.80 | 79.60 | 72.80

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.

## Test · Joint Success@10 (%) · 448 queries

Method | BM25 | E5 | BGE | Hybrid
---|---:|---:|---:|---:
top1 | 49.11 | 49.11 | 59.15 | 54.02
top2 | 49.11 | 48.44 | 56.47 | 53.12
top3 | 36.83 | 38.39 | 45.54 | 41.07
top5 | 19.20 | 21.21 | 25.89 | 21.43
all | 8.26 | 12.50 | 16.74 | 9.82
alone | 16.96 | 19.42 | 26.12 | 23.66
recent2 | 16.07 | 14.29 | 19.20 | 15.85
without_completeness | 49.55 | 49.33 | 57.81 | 54.24
without_similarity | 48.44 | 46.21 | 55.80 | 52.01
without_overlap | 48.66 | 47.77 | 56.92 | 52.46
without_dependency | 42.41 | 43.97 | 51.79 | 47.99
adaptive | 48.66 | 48.88 | 58.48 | 52.90
oracle | 61.16 | 61.16 | 70.31 | 67.63
raw_top2 | 8.93 | 10.27 | 12.05 | 8.26
user | 8.71 | 16.52 | 20.09 | 12.95
random | 10.04 | 11.16 | 16.74 | 9.38
cleaned | 30.36 | 29.91 | 41.07 | 31.92
cleaned_intent | 32.59 | 30.80 | 43.75 | 35.04
combined | 37.95 | 40.40 | 50.89 | 36.61
protected_only | 17.86 | 19.87 | 24.33 | 13.84
intent_history | 8.71 | 12.95 | 17.86 | 10.49
rewrite | 36.83 | 33.26 | 34.15 | 38.84
canard | 40.62 | 41.07 | 43.75 | 44.87
esens_rules | 9.60 | 12.95 | 16.96 | 10.71
proposed | 14.96 | 17.19 | 18.53 | 1.56
selective | 17.86 | 19.87 | 24.33 | 13.62
cross_encoder | 36.83 | 25.67 | 29.24 | 38.17

Intervals are pointwise 95% conversation bootstrap intervals. Experiment 21 development points are descriptive. Empty stale and joint fields indicate unavailable judgments.
