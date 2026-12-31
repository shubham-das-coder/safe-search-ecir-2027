# How much history does a correction need?

[Experiment 26](exp26/README.md) extends the fixed one-turn comparison to all 1,239 test corrections with identical extraction for both policies. The full-population Joint Success@10 differences ranged from 0.00 to +1.61 percentage points, all Holm-adjusted p ≥ .31. On the 791 cases missed by the original rule, adaptive BM25 gained 2.78 points (adjusted p = .016). Its labelled stale share also rose by 0.56 points on that subset, alongside a 3.41-point increase in Recall@10. These results use previously studied test data.

[Study](STUDY.md) · [Prior transfer results](TRANSFER.md) · [Reproduction](../README.md) · [21](exp21/README.md) · [22](exp22/README.md) · [23](exp23/README.md) · [24](exp24/README.md) · [25](exp25/README.md)

**One selected turn remains a strong default.** On 448 parsed ConvRevise test questions, adaptive depth fell 0.22–1.12 percentage points short of one turn on Joint Success@10. Its differences from two turns ranged from −0.45 to +2.01 points. All eight adjusted p values were 1.0. These data establish neither superiority nor equivalence.

| Joint Success@10 (%) | BM25 | E5 | BGE | Hybrid |
|---|---:|---:|---:|---:|
| Adaptive on development | 59.60 | 49.20 | 70.80 | 64.40 |
| Adaptive on test | 48.66 | 48.88 | 58.48 | 52.90 |
| One turn on test | 49.11 | 49.11 | 59.15 | 54.02 |
| Two turns on test | 49.11 | 48.44 | 56.47 | 53.12 |
| Oracle on test | 61.16 | 61.16 | 70.31 | 67.63 |

## 21 · Selection and inference

Use the earlier parsed Correction populations, with 250 development questions screened against train and test by conversation, final question and judged passage. Rank complete question–answer pairs with frozen MiniLM against the parsed positive request. Sum four signals with unit coefficients.

* Subtract the number of distinct content terms in the request divided by six, capped at one.
* Add the mean tanh(logit / 6) over the two highest-scoring turns.
* Subtract the share of those turns containing a rejected term absent from the request.
* Add one for a referential or continuation cue in the request.

Grid search in quarter steps on development alone maximized pooled joint hits across the four retrievers (610/1,000). Require all budgets to occur and break ties by lower total depth then grid order. Below −1.75 use zero, below −0.50 use one, otherwise two. Restore chronological order and retain the original correction. The test choices were 22, 234 and 192 respectively. Ablations zero one decision signal while retaining the same thresholds and semantic turn ordering. Removing the dependency cue reduced test joint success by 4.9–6.7 points descriptively. The oracle consults judgments, maximizing joint success then reciprocal rank among these three budgets, or reciprocal rank alone without stale labels.

Reuse Experiment 18 rankings, the Experiment 19 development runs plus fresh top-one searches, and test controls from 7, 16, 17, CANARD and 20. Raw top-two scores turns with the unparsed question. See [all controls](exp21/summary.csv). The selected test population and methods reflect previous exploration. Coverage does not extend to every correction.

All experiment folders contain paired adaptive-minus-comparator differences, relative effects where defined, pointwise 95% conversation bootstrap intervals and two-sided paired conversation sign flips. Use seed 42, 10,000 draws and Holm within experiment and population across systems, contrasts and available primary measures. Joint requires gold and no labelled stale in ten. Exposure divides labelled stale hits by ten. Recall, binary nDCG and MRR use the original evaluator. Different populations are unpaired and their differences descriptive. Repeated analyses share observations.

With 520 tests in Experiment 21 the smallest attainable adjusted value for the first ordered test is 520/10,001 = 0.052. Preserve the [primary analysis](exp21/paired.csv). A [post hoc sensitivity check](exp21/exact_sensitivity.csv) convolves the two equally likely signs of each conversation's integer joint difference, retaining Monte Carlo p values for other outcomes before the same Holm adjustment. Gains over full history of 36.4–43.1 points survive this check on all systems. Neither fixed-budget conclusion changes.

## 22 and 24 · External validation

[MANtIS](https://alexanderblnf.github.io/conversational-search-dataset/) supplies real Stack Exchange exchanges. The intent archive supports next-response retrieval. Use the first eligible user negative feedback (NF) followed by an agent response in an alternating annotated conversation. Rank the observed next reply among distinct annotated-dialogue agent replies from position four onward in that split. Other replies remain unjudged. This is a derived open response pool, with no official passage qrels, verified solution labels or stale annotations. Negative feedback can report a failed fix without correcting a topic. Earlier responses can be distractors. No synthetic edits or stale-label substitutions enter evaluation.

The [transfer split](exp22/README.md) has 66 conversations and 429 candidates. Adaptive MRR ranged from .392 to .478. Only oracle contrasts survived adjustment. The [held-out split](exp24/README.md) has 67 conversations and 422 candidates. Only four have more than one prior turn. The rule parser identified a rejection in one transfer query and zero held-out queries. Most decisions therefore relied on the raw feedback. Joint success and exposure are unavailable. Independent validation of stale avoidance remains open.

Before external retrieval, hash the thresholds, benchmark, archive and splits, model files, configuration, selection, evaluation and retrieval code. Screen annotated train, development and test in order for reused source posts, titles, opening questions and normalized turns of at least 45 characters, including ConvRevise question checks. No annotated development or test conversations were removed. [Audit](exp24/contamination.json) confirms zero common selected openings, feedback strings or exact replies across the two external pools. The held-out split was new to this project evaluation. Pretraining exposure and paraphrases cannot be ruled out. No MANtIS outcomes selected parameters. [Split differences](exp24/differences.csv) combine changes in task, history length, corpus and label density.

On held-out feedback the adaptive MRR gain over zero history was .242 for BM25 (95% CI .132–.353) and .216 for Hybrid (.114–.317), both Holm p = .0116. Neither dense-only gain survived. No advantage over one or two turns survived.

## 23 · What the comparisons establish

No original external system was run. All comparisons use the same parsed 448 questions, corpus and underlying system for each pair. Input construction and candidate generation vary by method. Cached runs can differ in floating-point ties.

* [MemRevise](https://github.com/DataScienceUIBK/MemRevise) requires a distilled writer and a separate vLLM environment incompatible with the pinned Windows stack. The memory proxy reuses Experiment 17 cleaned intent, deleting turns matching rejected terms. It lacks the writer, graph and reactivation.
* [HAConvDR](https://github.com/fengranMark/HAConvDR) trains a conversational dense retriever. Substitution would change the fixed encoders. The history proxy keeps up to two positive-logit turns. It only tests relevance filtering.
* [E-SENS](https://aclanthology.org/2026.groundlm-1.28/) uses a trap query. No compatible official implementation was located. Experiment 7 reproduces the normalized penalty at 0.2 with rule-generated traps on the original top 100. Lexical and hybrid versions are adaptations.

Adaptive joint success exceeded all three proxies on all systems in [this smaller family](exp23/paired.csv), adjusted p ≤ .040. This gives no ranking against the original published systems.

## 25 · Why replication changed

![Adaptive outcomes](exp25/outcomes.png)

[Failures](exp25/failures.csv) stratify by system, population, source, history length, requested depth and correction wording (multiple topics, intent first, rejection first or NF). Missing gold includes stale-only and neither. Mixed lists contain both. Excessive removal means a larger budget rescued a failure, insufficient means a smaller budget did. Both can apply. Use hit for unlabelled stale status and joint otherwise. These indicators are counterfactual diagnostics within depths 0–2. Blank means unassessed. Actual retained counts are in budgets.csv.

For BGE, adaptive joint success fell from 58.5% to 30.1% on 73 replication cases. Mixed lists rose from 2.7% to 43.8% even as missing gold fell from 38.8% to 26.0%. [Reweighting](exp25/replication.csv) test strata to replication proportions by source, length and wording predicts 64.5%. Adding stale count leaves only 46 matched replication cases (61.6% versus 34.8%). With unchanged rankings and one uniformly sampled stale ID, expected success is 59.3% versus 57.5% overall. This sensitivity analysis relaxes the endpoint. Label multiplicity matters, and matching does not isolate a causal effect.

## Cost and reproducibility

Each latency.csv profiles adaptive search on up to 12 seeded queries per population after one warm-up, using CORAL for internal comparisons. Timings include scoring each turn once, policy construction and one search. Hybrid sums component and fusion times. Test selector and decision means were 35.6 and 0.51 ms respectively. Total means were 197, 87, 82 and 248 ms in table order. Shared hardware, concurrent analysis, memory mapping and short samples limit precision. Indexing and model loading are excluded. Historical comparator timings are not directly comparable. Per-question decision_ms records offline routing from cached logits and is repeated across variants. See [commands](../README.md).
