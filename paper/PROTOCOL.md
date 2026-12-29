# Correction retrieval study

## Reproduction

Use the repository's Python 3.11 environment, the original corpora, indexes, frozen weights, full runs and local MS MARCO MiniLM L6 v2 cross-encoder. The original setup is in [README](../README.md). The extended scripts do not modify the original rankings. The only new model download is [T5-CANARD](https://huggingface.co/castorini/t5-base-canard/tree/f0f21fc4cae5dc130d97e4fa4dc07d7710875b7b). The project pins the revision and checks the weight file's SHA-256 digest. The blocks below run from the repository root. Run the two GPU jobs sequentially on 4 GB hardware to reduce memory pressure.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install sentencepiece==0.2.1
& $py -m unittest discover
& $py -X utf8 -m research.verify_paper
& $py -X utf8 -m research.paper_metrics
& $py -X utf8 -m research.sensitivity
& $py -X utf8 -m research.latency
& $py -X utf8 -m research.annotation
& $py -X utf8 -m research.fetch_canard
& $py -X utf8 -u -m research.exp17
& $py -X utf8 -u -m research.canard
& $py -X utf8 -u -m research.report17
& $py -X utf8 -m research.paper_figures
& $py -X utf8 -m research.paper_tables
~~~

GPU jobs resume from local checkpoints. Archive results/exp17 and results/canard before changing any input, local model, software version, index or intervention. Do not run two writers against the same output. Summary CSVs are in paper/tables, plots in paper/figures. Raw rankings, model files, input text, and reviewer packets stay under ignored directories.

## Experiment 17 population

The main analysis includes all 448 test Corrections for which the previously frozen parser extracts a rejected topic (36.2% of 1,239). No additional parser tuning. TopiOCQA contributes 182, OR-QuAC 158 and CORAL 108. Each question searches the entire corresponding collection, with 100 candidates per ranking. BM25, E5-small-v2, BGE-small-en-v1.5 and reciprocal-rank fusion of BM25 and E5 use existing indexes and preprocessing. Systems are dependent because of shared queries and fusion.

A secondary replication uses parseable benchmark training corrections. Exclude an exact case-folded trimmed final question, conversation ID, or either gold or stale passage ID (within source) present anywhere in test or development. Of 89 parseable records, 74 survive the overlap screen and 73 have stale labels. The unlabelled row was detected on the first partial run. That run was archived, then both experiments restarted using the labelled population. There are 58 CORAL, 15 TopiOCQA and zero OR-QuAC questions. This check shares collection construction and templates. It is exploratory and does not establish external generalization. No training on these rows was performed in this extension. Prior model pretraining may overlap.

## Ranking variants

| Key | Input and action |
|---|---|
| full / none | Original correction with all preceding turns or with none |
| rewrite | Parser's positive request alone |
| user / recent | All prior user utterances or the final two complete turns with the original correction |
| random | Drop as many whole turns as targeted filtering, sampled uniformly once per item with a stable seed. May include target turns. |
| nearby | Replace each targeted deletion with the nearest unused non-target turn, earlier index first on ties. Only possible when there are enough alternatives. Compare on the paired subset. |
| ce_top2 | Score each user–answer turn against the positive request using the frozen MS MARCO MiniLM L6 v2 cross-encoder. Retain the highest two in chronological order with the original correction. |
| canard | Feed chronological user and answer strings and final question separated by triple pipes to T5-CANARD. Left truncate to 512 tokens, greedy decoding up to 64 new tokens. Use the original question if empty. This rewrites queries only. |
| cleaned | Remove prior turns containing at least one content word from the rejected span absent from the intended span. Preserve original correction. |
| intent_history | Retain history and use only the positive request in the final turn. |
| cleaned_intent | Apply both turn filtering and final rejection deletion. |
| protected_only / combined | Rerank intent_history or cleaned_intent candidates, respectively, with the same protected penalty. |
| selective16 / cross_encoder16 | Existing Experiment 16 selective policy and passage reranker, restricted to matching test IDs. These use the previous retrieval implementation. |

The protected score is normalized candidate retrieval score minus a frozen source/system weight times maximum normalized matching score across rejected phrases times one minus normalized intended-request matching score. Each score vector uses its own min–max range, with constants mapped to zero. The weight comes from Experiment 7 development selection. It has not been optimized for this method. This comparison evaluates the intended-topic protection component of Experiment 16. It does not implement a learned state manager. The nearest alternative controls for proximity without an exact position match. Random deletion uses one realization. The separate word-budget control in Experiment 12 can truncate sentences and favors earlier positions.

After viewing the first source (CORAL), we added four exploratory comparisons of the learned two-turn selector against recent history, standalone intent, T5-CANARD and full history. They share the split-level adjustment family with the other contrasts. After viewing OR-QuAC we also evaluated the learned selector as a full policy with original retrieval as fallback. Those comparisons use the policy-level adjustment family. No ranking rule or weight was changed. The learned selector scores each turn using the parsed positive request but sends the full correction to the retriever. T5-CANARD receives the raw conversation. The methods have different access to the parser.

The all-corrections policy evaluation reuses the same 448 results plus original retrieval for the other 791 cases when using filtered methods. The rewrite, selective and cross-encoder comparisons use the actual Experiment 16 fallback for those 791 questions. Full history uses Experiment 17 on eligible cases and Experiment 16 elsewhere. The files tagged replication_checks count per-query disagreements with Experiment 12 at tolerance 1e-8. Dense batching can change ties or scores. Keep new comparisons within a single run whenever possible.

## Estimands and inference

* Top-10 joint success requires at least one labelled gold and no labelled stale result. This is stricter than gold outranking stale. Unjudged passages are unknown. When stale annotations are unavailable the joint and exposure measures are missing. See the labelled denominator in metrics.csv.
* Exposure is the fraction of the top ten labelled stale. Weighted exposure normalizes log-discounted stale mass by all ten position weights. Stale hit indicates at least one stale result. MRR uses the first relevant hit through rank ten. Recall uses all gold IDs through rank 100.
* In transitions.csv, initial counts successful queries before intervention. Loss divides by prior successes, gain by prior failures. The analogous tradeoff.csv uses gold hits alone. A lost gold hit is an observed transition, not proof of deliberate suppression.
* Experiment 2 subtracts the isolated explicit-minus-implicit gap from that gap with history. Experiment 6 compares these within-query interactions to BM25. Experiment 3 estimates each question's least-squares linear slope over mention counts 0–3. Experiments 5 and 14 use OLS with conversation-clustered CR1 intervals, adjusting for word count, prior turns, stale count and source. Corrections and CORAL are reference levels. The E5 slope is per 0.1 cosine increase. Binary responses use linear probability models. Intervals are pointwise.
* Experiment 7 sensitivity is a post-hoc diagnostic on 448 eligible questions. It recovers the normalized rejection score from the E-SENS-style rule scores and verifies both original penalty score vectors. Scores are rounded to 12 decimal places before stable sorting. All points keep the same initial candidate pool. The test curves are never used for model selection.
* Experiments 9 and 15 measure first observed success after initial failure. Late successes are censored for subsequent stability. Sustained success and relapse condition on a success before the final checkpoint, including initial successes. Gold loss and stale return may coincide. First_later averages the first observed successful turn or attempt among recoveries alone. The time average uses linear interpolation between checkpoints. Cumulative recovery curves use initial failures as the fixed denominator. Synthetic checkpoints cannot establish natural user behavior.
* Experiment 13 reports per-item minima, maxima and any changes across seven formulations. Experiment 11 gaps subtract restoration from ordinary return at each lag. Seven underlying items and proxy labels preclude reliable inferential claims. Experiment 8 has no verified restoration cases. Experiment 4 has final-turn labels only. Experiment 16 action labels are unavailable.
* Empirical paired intervals resample source–conversation clusters with replacement 10,000 times using seed 42, retaining query weighting. Two-sided p-values use 10,000 cluster sign flips. Holm adjustment is separate within each new experiment in tests.csv, within each split in exp17_tests.csv, and within policy_tests.csv. These are exploratory families, not correction across every analysis in this project. Original reports keep their original families. Interpret confidence intervals alongside absolute differences. Absence of a significant difference does not demonstrate equivalence.
* BM25 timing uses a warmed index, three warm-up queries per source, a seeded randomized method order and cleared query cache. It includes parsing where applicable and scoring through ranked indices, excluding disk initialization, passage rendering and network latency. GPU experiments ran concurrently on this machine. These wall times describe one workstation and should be repeated on idle hardware before publication.

## Independent review

Open [review.html](review.html) locally. Give each reviewer only their assigned results/review_packet/A.jsonl or B.jsonl. Keep raw text local and comply with the source licenses. There are 60 randomly sampled questions per source and parser eligibility stratum. These 360 items support a stratified audit. The balanced proportions differ from the benchmark population.

1. Reviewers work independently, blind to parser output, rankings and the other reviewer's decisions. Record the final user's requested action. Suppress excludes a topic now. Maintain continues an earlier exclusion. Restore explicitly reopens a prior exclusion. Retain requires no change. Clarify indicates a material ambiguity requiring user input. Uncertain indicates insufficient evidence to judge.
2. Copy the smallest complete requested clause(s) and rejected topic phrase(s) verbatim. Exclude pure rejection cues from rejected spans. Leave implicit spans empty and explain them in notes. Mark useful and obsolete turns separately. A mixed turn may receive both flags. Unmarked turns are neutral.
3. Record the judgment, export regularly, and reopen the most recent export to resume. Preserve both independent exports. Put completed files under their original A.jsonl and B.jsonl filenames. Run the command below. The scorer rejects incomplete packets and changed source text.
4. Resolve disagreements in a separate adjudicated.jsonl using the same schema. Rerun scoring to calculate parser token F1 by eligibility. Agreement uses Cohen's kappa for actions and mean token/turn overlap F1 for spans and flags. Two empty lists score one. These are agreement measures, not independent validation of retrieval relevance.

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -m research.annotation --score
~~~

No human labels were produced by the automated analysis. Experiment 10 is excluded.
