# Qwen3.8-27B through the IDA LLM API

Development results for the six README experiments, generated on 22 December 2026. These are development questions, not the held-out test. Do not pool them with the earlier Qwen3-0.6B runs.

## Runs

| Run | Folder in `results/` | Status |
|---|---|---|
| Trial, 5 Correction questions | `convrevise_dev_run_bm25_Qwen3.8-27B_seed42_20261222T102748164586Z` | Complete |
| Main, all 431 questions, thinking disabled | `convrevise_dev_run_bm25_Qwen3.8-27B_seed42_20261222T102957419428Z` | Complete |
| Second, all 431 questions, thinking enabled for topic extraction only | `convrevise_dev_run_bm25_Qwen3.8-27B-topicthink_seed42_20261222T113703008688Z` | Running, not yet included |

## Setup

- Model `qwen-3.8-27b`, with the tokenizer of `Qwen/Qwen3.8-27B` at `37561816e66b5b9153b1b64c10968c18c1e6f4a0` for the input budgets.
- Temperature 0, seed 42, thinking disabled. Rewrites are limited to 64 tokens, topics and answers to 128, with five passages for the reader and penalty 0.5.
- Prompts, BM25 retrieval and metrics are those of the GPU pipeline.
- The API controls the model's precision and batching, so repeated calls may differ slightly even at temperature 0. The BF16 guarantee in the README covers local GPU runs only.

## Main run: experiments 1 to 5

Original history, all six tiers together.

| Method | GoldHit@5 (n=431) | StaleHit@5 (n=330) | SafeGold@5 (n=330) | MRR@10 (n=431) | Answered |
|---|---|---|---|---|---|
| raw_query | 6.5% (28) | 2.4% (8) | 7.9% (26) | 0.046 | 53 |
| full_history | 42.0% (181) | 2.4% (8) | 44.8% (148) | 0.301 | 162 |
| recent_history | 21.8% (94) | 8.8% (29) | 23.3% (77) | 0.166 | 112 |
| correction_aware | 41.3% (178) | 2.1% (7) | 43.6% (144) | 0.290 | 160 |
| contrastive | 41.3% (178) | 2.1% (7) | 43.6% (144) | 0.290 | 160 |

StaleHit@5 and SafeGold@5 exclude 101 questions without stale labels. Answered counts replies other than UNANSWERABLE. It does not measure correctness.

GoldHit@5 by tier, in percent:

| Tier | n | raw_query | full_history | recent_history | correction_aware | contrastive |
|---|---|---|---|---|---|---|
| Follow-up | 69 | 8.7 | 49.3 | 44.9 | 47.8 | 47.8 |
| Correction | 87 | 10.3 | 48.3 | 20.7 | 46.0 | 46.0 |
| Self-repair | 42 | 0.0 | 38.1 | 7.1 | 40.5 | 40.5 |
| Value revision | 44 | 2.3 | 40.9 | 36.4 | 38.6 | 38.6 |
| Return-1 | 107 | 8.4 | 34.6 | 19.6 | 35.5 | 35.5 |
| Return-2+ | 82 | 3.7 | 41.5 | 6.1 | 40.2 | 40.2 |

- Rewriting from the full history finds the gold passage far more often than the raw question or the last two exchanges.
- correction_aware shows no clear benefit over full_history. They differ by three gold hits and one stale hit.
- **contrastive was not effectively tested.** See the limitation below.

## Main run: experiment 6

Change in GoldHit@5 after removing the whole history (`empty`), in percentage points with 95% intervals, n=431:

| Method | Change | Interval |
|---|---|---|
| raw_query | 0.0 | 0.0 to 0.0 |
| full_history | -33.6 | -39.2 to -27.9 |
| recent_history | -13.5 | -17.4 to -9.9 |
| correction_aware | -32.5 | -38.1 to -27.0 |
| contrastive | -32.5 | -38.1 to -27.0 |

drop_first, drop_second and drop_both changed one history out of 431, so they give no usable evidence.

## Limitation: topic extraction without thinking

contrastive and the three drop conditions need the model to list the topics the user rejected. With thinking disabled, as the protocol specifies, Qwen3.8-27B returned an empty list for 430 of 431 questions, including explicit rejections. As a result contrastive retrieved the same evidence as correction_aware for all but one question. This is not evidence that suppression has no effect.

Local and API token counts matched on the checked prompts, and sending the exact token IDs also gave an empty list for four of five questions, so a client fault is unlikely. With thinking enabled, the model listed two rejected topics for each of those five questions.

The second run enables thinking for topic extraction only (`configs/ida_topic_thinking.yaml`, up to 32,768 tokens). This departs from the original protocol and must be reported as such.

## Files

Each run folder holds `summary.csv` (retrieval scores), `answers.csv` and `answers.jsonl` (answers and evidence), `generated_queries.jsonl`, `retrieval_results.jsonl`, `topics.json`, `paired_deltas.csv`, `counterfactual.csv`, `counterfactual_pairs.csv`, `results.tex`, figures and `manifest.json`. Experiments 1 to 5 share these files through the `method` column. The four history conditions have their own subfolders. Checkpoints, logs and hardware details stay on the machine that ran the experiments.

## Reproduce

No GPU is needed. Install the README requirements in `.venv`, then:

```bash
export IDA_LLM_API_KEY=...
py=.venv/bin/python
"$py" -m src.download configs/ida.yaml   # tokenizer only
"$py" -m src.main prepare
"$py" -m src.main validate
"$py" -m src.main build-index
"$py" -m src.main run --config configs/ida.yaml --tier Correction --rows 5 --counterfactual
"$py" -m src.main run --config configs/ida.yaml --counterfactual
"$py" -m src.main run --config configs/ida_topic_thinking.yaml --counterfactual
```

`src/api.py` sends each stage as one Batch API file, split only at 1M requests or 900 MB. There are three stages: original rewrites and topics, the same for the changed histories, then all answers. Sets of 50 requests or fewer, and any failures left over from a batch, use live calls. Replies are cached in `.cache/ida.sqlite`, so identical requests are not sent again. Resume an interrupted run with `--resume` as described in the README.
