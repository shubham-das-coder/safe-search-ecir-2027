# Ministral-3-14B-Instruct-2512 through the IDA LLM API

Development results for the six README experiments on all 431 questions, generated on 22 December 2026. These are not held-out test results. The setup, metrics and file layout are those of the [Qwen3.8-27B runs](ida-qwen3.8-27b.md), except as noted here.

Results: `results/convrevise_dev_run_bm25_Ministral-3-14B-Instruct-2512_seed42_20261222T174743987067Z`

- API model `ministral-3-14b-instruct-2512`, tokenizer of `mistralai/Ministral-3-14B-Instruct-2512` at `d5c22c88d8d86ab6a1eb7a0a804720a111810dee`. Local and API token counts matched on all 12 checked prompts.
- The model has no thinking mode, so the thinking switch is not sent. Compare it with the main Qwen run, which has thinking disabled.
- Every condition has 2,155 answers and no request failed. Four rewrites in the original condition hit the 64-token limit and fell back to the raw question.

## Experiments 1 to 5

| Method | GoldHit@5 (n=431) | StaleHit@5 (n=330) | SafeGold@5 (n=330) | MRR@10 (n=431) | Answered |
|---|---|---|---|---|---|
| raw_query | 6.5% (28) | 2.4% (8) | 7.9% (26) | 0.046 | 132 |
| full_history | 41.1% (177) | 4.5% (15) | 40.9% (135) | 0.292 | 272 |
| recent_history | 19.3% (83) | 18.8% (62) | 19.1% (63) | 0.138 | 199 |
| correction_aware | 36.7% (158) | 3.6% (12) | 37.3% (123) | 0.256 | 281 |
| contrastive | 36.4% (157) | 3.6% (12) | 37.0% (122) | 0.255 | 279 |

Answered counts complete replies other than UNANSWERABLE. It does not measure correctness.

GoldHit@5 by tier, in percent:

| Tier | n | raw_query | full_history | recent_history | correction_aware | contrastive |
|---|---|---|---|---|---|---|
| Follow-up | 69 | 8.7 | 44.9 | 39.1 | 46.4 | 46.4 |
| Correction | 87 | 10.3 | 42.5 | 19.5 | 36.8 | 36.8 |
| Self-repair | 42 | 0.0 | 42.9 | 11.9 | 28.6 | 26.2 |
| Value revision | 44 | 2.3 | 29.5 | 31.8 | 29.5 | 29.5 |
| Return-1 | 107 | 8.4 | 41.1 | 13.1 | 35.5 | 35.5 |
| Return-2+ | 82 | 3.7 | 41.5 | 7.3 | 37.8 | 37.8 |

correction_aware found fewer gold passages than full_history: -4.4 points, 95% interval -7.9 to -0.9, 18 questions gained and 37 lost. The change in stale hits is unclear: -0.9 points, interval -2.7 to 0.9.

## Experiment 6

Change in GoldHit@5 after removing the whole history (`empty`), in percentage points with 95% intervals, n=431:

| Method | Change | Interval |
|---|---|---|
| raw_query | 0.0 | 0.0 to 0.0 |
| full_history | -32.3 | -38.5 to -25.5 |
| recent_history | -10.4 | -14.2 to -6.9 |
| correction_aware | -27.1 | -33.3 to -21.0 |
| contrastive | -26.9 | -33.0 to -20.9 |

drop_first, drop_second and drop_both changed only 12 histories, too few for a conclusion.

## Limitation: contrastive was not effectively tested

Only 12 of 431 questions had usable rejected topics, so contrastive is nearly identical to correction_aware. This is not evidence about suppression.

The other 419 replies were invalid under the parser. In 418 the model wrote `[]` followed by a second list in a code block. That second list was also empty in 392 of them, so a more lenient parser could recover at most 26 more questions. The remaining reply listed three topics, above the limit of two. The parser was left unchanged to keep the protocol.

## Comparison with Qwen3.8-27B

GoldHit@5 / StaleHit@5, in percent, on the same questions:

| Method | Ministral-3-14B | Qwen3.8-27B | Qwen3.8-27B, thinking for topics |
|---|---|---|---|
| raw_query | 6.5 / 2.4 | 6.5 / 2.4 | 6.5 / 2.4 |
| full_history | 41.1 / 4.5 | 42.0 / 2.4 | 42.0 / 2.4 |
| recent_history | 19.3 / 18.8 | 21.8 / 8.8 | 21.8 / 8.8 |
| correction_aware | 36.7 / 3.6 | 41.3 / 2.1 | 41.3 / 2.1 |
| contrastive | 36.4 / 3.6 (not tested) | 41.3 / 2.1 (not tested) | 36.7 / 0.6 |

raw_query retrieval does not use the model, so its scores are the same. No significance test was run between models. Only the last column tests contrastive.

## Reproduce

```bash
.venv/bin/python -m src.download configs/ida_ministral.yaml
.venv/bin/python -m src.main run --config configs/ida_ministral.yaml --counterfactual
```
