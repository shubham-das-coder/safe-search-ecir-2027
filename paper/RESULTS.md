# Experiment 17 results

[Study](STUDY.md) · [Protocol](PROTOCOL.md) · [Complete results](tables/exp17.csv) · [Paired tests](tables/exp17_tests.csv)

Each entry gives **joint success (%) / MRR / stale exposure (%)** at rank ten. Higher is better for the first two measures. Lower is better for exposure. Differences below use unrounded values.

![Methods on the main population](figures/retrieval.png)

## Parsed test corrections · 448

| Method | BM25 | E5 | BGE | Hybrid |
|---|---:|---:|---:|---:|
| Full history | 8.3 / 0.085 / 16.9 | 12.5 / 0.095 / 9.2 | 16.7 / 0.091 / 11.4 | 9.8 / 0.101 / 14.4 |
| Correction alone | 17.0 / 0.157 / 4.8 | 19.4 / 0.117 / 0.7 | 26.1 / 0.146 / 1.1 | 23.7 / 0.178 / 3.0 |
| User turns | 8.7 / 0.137 / 9.6 | 16.5 / 0.134 / 5.4 | 20.1 / 0.202 / 7.6 | 12.9 / 0.161 / 9.6 |
| Two latest turns | 16.1 / 0.073 / 12.5 | 14.3 / 0.077 / 11.4 | 19.2 / 0.097 / 12.0 | 15.8 / 0.091 / 12.6 |
| Random deletion | 10.0 / 0.114 / 12.8 | 11.2 / 0.111 / 8.2 | 16.7 / 0.098 / 9.6 | 9.4 / 0.117 / 11.3 |
| MiniLM top two turns | 49.1 / 0.262 / 1.9 | 48.4 / 0.278 / 1.5 | 56.5 / 0.303 / 1.4 | 53.1 / 0.287 / 1.8 |
| T5-CANARD | 40.6 / 0.255 / 2.1 | 41.1 / 0.296 / 2.8 | 43.8 / 0.312 / 3.1 | 44.9 / 0.305 / 2.8 |
| Intended request alone | 36.8 / 0.201 / 0.0 | 33.3 / 0.183 / 0.1 | 34.2 / 0.179 / 0.1 | 38.8 / 0.231 / 0.0 |
| History + intent | 8.7 / 0.090 / 16.8 | 12.9 / 0.098 / 9.1 | 17.9 / 0.095 / 11.4 | 10.5 / 0.108 / 14.2 |
| History + intent + penalty | 17.9 / 0.112 / 9.9 | 19.9 / 0.130 / 6.7 | 24.3 / 0.125 / 8.8 | 13.8 / 0.112 / 12.5 |
| Selective (16) | 17.9 / 0.112 / 9.9 | 19.9 / 0.130 / 6.7 | 24.3 / 0.125 / 8.9 | 13.6 / 0.113 / 12.5 |
| Passage reranker (16) | 36.8 / 0.187 / 1.1 | 25.7 / 0.119 / 1.3 | 29.2 / 0.152 / 1.1 | 38.2 / 0.189 / 1.0 |
| Filtered history | 30.4 / 0.203 / 5.9 | 29.9 / 0.202 / 3.5 | 41.1 / 0.217 / 3.3 | 31.9 / 0.226 / 5.3 |
| Filtered + intent | 32.6 / 0.207 / 5.1 | 30.8 / 0.208 / 3.5 | 43.8 / 0.221 / 2.9 | 35.0 / 0.236 / 4.7 |
| Filtered + intent + penalty | 37.9 / 0.211 / 3.3 | 40.4 / 0.234 / 2.2 | 50.9 / 0.256 / 1.8 | 36.6 / 0.230 / 4.0 |

### Paired change in joint success

Percentage points, with pointwise 95% conversation bootstrap intervals. An asterisk indicates Holm-adjusted p < 0.05 within the entire split. The nearby-turn comparison uses only feasible pairs.

| Left minus right | n | BM25 | E5 | BGE | Hybrid |
|---|---:|---:|---:|---:|---:|
| Targeted vs random deletion | 448 | +20.3 [+16.0, +24.8]∗ | +18.8 [+14.9, +22.7]∗ | +24.3 [+19.7, +29.0]∗ | +22.5 [+18.4, +26.7]∗ |
| Targeted vs nearby deletion | 256 | +9.8 [+4.7, +15.0]∗ | +11.3 [+6.7, +16.1]∗ | +18.0 [+12.3, +23.8]∗ | +14.5 [+9.8, +19.3]∗ |
| Targeted vs learned top two | 448 | -18.8 [-24.1, -13.5]∗ | -18.5 [-23.5, -13.7]∗ | -15.4 [-20.3, -10.6]∗ | -21.2 [-26.2, -16.2]∗ |
| Learned vs recent two turns | 448 | +33.0 [+27.9, +38.2]∗ | +34.2 [+29.3, +39.0]∗ | +37.3 [+32.2, +42.2]∗ | +37.3 [+32.4, +42.2]∗ |
| Learned top two vs intent alone | 448 | +12.3 [+7.0, +17.4]∗ | +15.2 [+9.8, +20.5]∗ | +22.3 [+16.8, +27.9]∗ | +14.3 [+8.9, +19.7]∗ |
| Deleting the current rejection after filtering | 448 | +2.2 [+0.9, +3.9] | +0.9 [-0.9, +2.7] | +2.7 [+0.7, +4.8] | +3.1 [+0.9, +5.4] |
| Adding filtered history to intent | 448 | -4.2 [-9.6, +1.1] | -2.5 [-7.8, +2.8] | +9.6 [+4.0, +15.3] | -3.8 [-9.4, +1.7] |
| Filtered intent vs T5-CANARD | 448 | -8.0 [-14.0, -2.2] | -10.3 [-16.4, -4.3] | +0.0 [-6.2, +6.2] | -9.8 [-16.1, -3.8] |
| Adding the protected penalty | 448 | +5.4 [+2.2, +8.6] | +9.6 [+6.5, +12.8]∗ | +7.1 [+4.2, +10.2]∗ | +1.6 [-0.4, +3.6] |
| Combined vs full history | 448 | +29.7 [+24.9, +34.6]∗ | +27.9 [+23.2, +32.7]∗ | +34.2 [+29.2, +39.2]∗ | +26.8 [+22.3, +31.3]∗ |

## Secondary replication · 73

| Method | BM25 | E5 | BGE | Hybrid |
|---|---:|---:|---:|---:|
| Full history | 5.5 / 0.043 / 16.3 | 2.7 / 0.040 / 11.0 | 5.5 / 0.041 / 14.0 | 2.7 / 0.043 / 17.0 |
| Correction alone | 9.6 / 0.257 / 9.6 | 28.8 / 0.208 / 3.8 | 32.9 / 0.288 / 5.3 | 17.8 / 0.279 / 7.7 |
| User turns | 9.6 / 0.166 / 11.9 | 20.5 / 0.174 / 10.5 | 19.2 / 0.306 / 14.5 | 12.3 / 0.224 / 15.3 |
| Two latest turns | 5.5 / 0.038 / 12.9 | 5.5 / 0.017 / 10.7 | 2.7 / 0.012 / 13.3 | 5.5 / 0.042 / 13.7 |
| Random deletion | 4.1 / 0.104 / 18.6 | 9.6 / 0.085 / 14.4 | 8.2 / 0.092 / 15.8 | 6.8 / 0.120 / 18.9 |
| MiniLM top two turns | 20.5 / 0.256 / 16.4 | 27.4 / 0.272 / 12.9 | 26.0 / 0.346 / 15.6 | 28.8 / 0.281 / 16.4 |
| T5-CANARD | 26.0 / 0.241 / 4.8 | 31.5 / 0.258 / 4.4 | 24.7 / 0.285 / 4.9 | 27.4 / 0.311 / 5.9 |
| Intended request alone | 20.5 / 0.262 / 6.0 | 32.9 / 0.252 / 3.8 | 27.4 / 0.312 / 4.9 | 28.8 / 0.298 / 6.4 |
| History + intent | 6.8 / 0.044 / 16.7 | 2.7 / 0.043 / 11.6 | 5.5 / 0.052 / 14.1 | 4.1 / 0.044 / 16.8 |
| History + intent + penalty | 6.8 / 0.068 / 11.1 | 6.8 / 0.072 / 7.5 | 6.8 / 0.069 / 12.3 | 4.1 / 0.045 / 14.4 |
| Filtered history | 15.1 / 0.277 / 16.0 | 20.5 / 0.257 / 11.2 | 26.0 / 0.268 / 13.3 | 17.8 / 0.272 / 16.6 |
| Filtered + intent | 17.8 / 0.279 / 15.3 | 19.2 / 0.245 / 11.4 | 24.7 / 0.283 / 13.4 | 16.4 / 0.274 / 16.8 |
| Filtered + intent + penalty | 21.9 / 0.294 / 14.5 | 23.3 / 0.277 / 11.4 | 27.4 / 0.335 / 12.7 | 21.9 / 0.294 / 15.1 |

### Paired change in joint success

Percentage points, with pointwise 95% conversation bootstrap intervals. An asterisk indicates Holm-adjusted p < 0.05 within the entire split. The nearby-turn comparison uses only feasible pairs.

| Left minus right | n | BM25 | E5 | BGE | Hybrid |
|---|---:|---:|---:|---:|---:|
| Targeted vs random deletion | 73 | +11.0 [+2.7, +19.2] | +11.0 [+2.7, +20.5] | +17.8 [+8.2, +27.4] | +11.0 [+2.7, +20.5] |
| Targeted vs nearby deletion | 37 | +8.1 [-2.7, +18.9] | +8.1 [-5.4, +21.6] | +21.6 [+8.1, +35.1] | +13.5 [+0.0, +27.0] |
| Targeted vs learned top two | 73 | -5.5 [-13.7, +2.7] | -6.8 [-16.4, +1.4] | +0.0 [-9.6, +9.6] | -11.0 [-20.5, -1.4] |
| Learned vs recent two turns | 73 | +15.1 [+6.8, +24.7] | +21.9 [+11.0, +32.9] | +23.3 [+13.7, +32.9]∗ | +23.3 [+13.7, +32.9]∗ |
| Learned top two vs intent alone | 73 | +0.0 [-8.2, +8.2] | -5.5 [-16.4, +5.5] | -1.4 [-12.3, +9.6] | +0.0 [-12.3, +12.3] |
| Deleting the current rejection after filtering | 73 | +2.7 [+0.0, +6.8] | -1.4 [-4.1, +0.0] | -1.4 [-4.1, +0.0] | -1.4 [-4.1, +0.0] |
| Adding filtered history to intent | 73 | -2.7 [-12.3, +6.8] | -13.7 [-23.3, -4.1] | -2.7 [-15.1, +9.6] | -12.3 [-23.3, -2.7] |
| Filtered intent vs T5-CANARD | 73 | -8.2 [-20.5, +4.1] | -12.3 [-23.3, -1.4] | +0.0 [-11.0, +11.0] | -11.0 [-23.3, +1.4] |
| Adding the protected penalty | 73 | +4.1 [-1.4, +9.6] | +4.1 [-1.4, +9.6] | +2.7 [+0.0, +6.8] | +5.5 [+1.4, +11.0] |
| Combined vs full history | 73 | +16.4 [+6.8, +26.0] | +20.5 [+12.3, +30.1]∗ | +21.9 [+12.3, +31.5]∗ | +19.2 [+11.0, +28.8] |

## Full test policy · 1,239

| Method | BM25 | E5 | BGE | Hybrid |
|---|---:|---:|---:|---:|
| Full history | 11.9 / 0.124 / 14.0 | 14.6 / 0.153 / 7.9 | 17.7 / 0.116 / 8.8 | 12.8 / 0.158 / 12.3 |
| MiniLM top two turns | 26.6 / 0.188 / 8.6 | 27.6 / 0.219 / 5.1 | 32.0 / 0.193 / 5.2 | 28.4 / 0.225 / 7.7 |
| Intended request alone | 20.4 / 0.138 / 1.6 | 21.1 / 0.114 / 0.4 | 23.8 / 0.129 / 0.6 | 23.5 / 0.155 / 1.2 |
| Selective (16) | 15.3 / 0.134 / 11.5 | 17.3 / 0.166 / 7.0 | 20.4 / 0.128 / 7.9 | 14.1 / 0.162 / 11.6 |
| Passage reranker (16) | 22.6 / 0.112 / 4.9 | 21.6 / 0.101 / 3.8 | 20.6 / 0.101 / 4.2 | 24.7 / 0.116 / 4.8 |
| Filtered history | 19.9 / 0.167 / 10.0 | 20.9 / 0.192 / 5.8 | 26.5 / 0.162 / 5.9 | 20.7 / 0.203 / 9.0 |
| Filtered + intent | 20.7 / 0.168 / 9.7 | 21.2 / 0.194 / 5.8 | 27.4 / 0.163 / 5.7 | 21.9 / 0.207 / 8.8 |
| Filtered + intent + penalty | 22.6 / 0.170 / 9.1 | 24.7 / 0.204 / 5.4 | 30.0 / 0.176 / 5.4 | 22.4 / 0.204 / 8.5 |

Outside the 448 eligible cases, the filtered policies return the original list. The standalone rewrite uses the original question alone when parsing fails. The wider policy comparison includes these fallback differences. See [paired policy tests](tables/policy_tests.csv).

## Reading the diagnostics

The [failure decomposition](tables/diagnosis.csv) partitions rankings into no gold in 100, gold at 11–100 only, gold mixed with stale evidence at 10, and joint success. Two additional columns count whether stale or gold evidence appears first within ten. These overlap the partition. [Transition counts](tables/exp17_transitions.csv) record gains and losses for the same items. For stale hit, a loss is desirable.

Matched baseline checks compare repeated conditions to the original Experiment 12. [Counts of query-level metric differences](tables/replication_checks.csv) include any numerical disagreement larger than 1e-8. The original selective and passage reranker rows use Experiment 16 outputs.
