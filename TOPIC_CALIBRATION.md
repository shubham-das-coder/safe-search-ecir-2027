# Topic change calibration

Use **0.800** for a common E5-small-v2 threshold when both predicted groups should contain at least 30% of each training set. This is the default in run.ps1, rag.py and study.py. Pass `-Threshold 0.78` to reproduce the previous setting. This experiment measures detection only.

## How the cutoff was chosen

We tested 2,001 cutoffs from -1 to 1 in steps of 0.001. A cosine strictly below the cutoff means change. The first question of each conversation is excluded. Every later question is paired with its immediately preceding observed question. Missing source turn numbers occur in 1,427 QReCC pairs. Excluding them gives similar change shares of 30.48% on train and 30.90% on test.

The 30% floor is an analysis choice. Among cutoffs meeting it on both training sets, we maximized the mean of change F1 and no-change F1 on 35,845 labeled TopiOCQA training pairs. QReCC has no topic labels and contributes only predicted group sizes. At 0.799, unconstrained macro F1 peaked at 57.25% but QReCC had 29.91% predicted changes. At 0.800, macro F1 was 57.18%. Optimizing change F1 alone selected 0.846 and marked 74.45% of TopiOCQA train as changes.

| Split | Predicted change | Predicted same | Change share |
|---|---:|---:|---:|
| TopiOCQA train | 15,359 | 26,582 | 36.62% |
| TopiOCQA validation | 838 | 1,471 | 36.29% |
| QReCC train | 16,124 | 36,554 | 30.61% |
| QReCC test | 4,236 | 9,440 | 30.97% |

These are predictions on all observed pairs. For analyses by annotated topic, retain TopiOCQA labels. Validation has 612 changes, 1,386 same-topic pairs and 311 unknown pairs. Exclude unknowns from accuracy metrics.

## Validation on 1,998 labeled TopiOCQA pairs

| Cutoff | Precision for change | Recall for change | Change F1 | Same F1 | Macro F1 |
|---|---:|---:|---:|---:|---:|
| 0.780 | 43.09% | 30.56% | 35.76% | 77.22% | 56.49% |
| 0.800 | 40.74% | 48.53% | 44.30% | 71.86% | 58.08% |

The higher cutoff found 110 additional true changes and produced 185 additional false alarms. The paired 95% bootstrap interval for the macro F1 difference was -0.25 to +3.45 percentage points (10,000 conversation resamples, seed 42). The gain is uncertain. The model misses about half of annotated changes, so use QReCC predictions as exploratory groups.

## Reproduction

Run `.venv/Scripts/python score_topics.py` followed by `.venv/Scripts/python select_topics.py`. The first command scores the four splits with the cached model. The second reuses the scores. See [results](results/topic_calibration/) for source checksums and model revision in manifest.jsonl, the full training grid, per-pair predictions, balance sensitivity and validation intervals. The original calibrate.py serves a different objective and tests six thresholds.
