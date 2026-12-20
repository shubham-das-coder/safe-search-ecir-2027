# When Does Conversational History Hurt Information Retrieval?

Preliminary study for SAFE-SEARCH at ECIR 2027. TopiOCQA is the primary benchmark and QReCC is the validation benchmark. The pipeline measures benefit and harm in both directions. No experimental findings are included in the initial setup.

## Project status

The Python 3.12 environment is in .venv. See [the original setup log](logs/setup.log), [model shortlist](MODELS.md), [data formats and sources](datasets/README.md) and [configuration](configurations/default.json).

## Local pilot

The pilot uses the distinct Gold_passage records embedded in TopiOCQA validation. Each condition includes up to 25 turns under the default configuration. Other turns' passages provide competition, with no random Wikipedia distractors. This small collection makes retrieval easier and limits generalization. Pilot metrics live under results/pilot and are labeled separately in combined tables. The following commands reuse the downloaded models on this computer.

```powershell
$env:HF_HOME="$PWD/.cache"
$env:HF_HUB_OFFLINE="1"
$env:OMP_NUM_THREADS="4"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py run --version pilot --models e5small bm25 e5base rrf
.\.venv\Scripts\python.exe main.py analyze
```

## Later execution on Windows

Run from the repository root. For a fresh model download, unset HF_HUB_OFFLINE.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py analyze
```

The analyze stage downloads evaluation queries and E5-small, normalizes records, infers labels, counts eligibility and saves sample selections. It does not fetch the large passage collections. Review results/sample/<dataset>/analysis/manual_review.csv. Enter true or false for human_transition and addition, replacement or none for human_requirement. Leave unknowns blank. Rerunning analysis preserves the review sheet and calculates raw agreement. Start a fresh review if the input or annotation rules change.

```powershell
.\.venv\Scripts\python.exe main.py prepare --version sample
.\.venv\Scripts\python.exe main.py run --version sample --datasets topiocqa --models bm25 e5small --experiments 1
.\.venv\Scripts\python.exe main.py run --version sample
.\.venv\Scripts\python.exe main.py report
```

Prepare adds corpus downloads and conversion. Run includes these prerequisites and generates tables, charts and a preliminary_analysis_report.md from completed sample metrics. Report rebuilds summaries from saved CSV files. Check feasibility, missing judgments, label agreement and sample effects before proceeding to the full comparison.

```powershell
.\.venv\Scripts\python.exe main.py run --version full
```

Each dataset uses its own index. Expect large transfers even for reduced collections. QReCC alone has a roughly 27.5 GB passage archive. Full exact E5 indexing stores one float32 vector per passage per encoder. Plan for hundreds of GB across raw files, JSONL, SQLite, FAISS and results. Sharding bounds index memory but exact scans can take substantial time. Search results are cached per query. Completed FAISS shards are reusable after interruption. Interrupted corpus conversion and incomplete BM25 indexing restart at the beginning. The download client requests byte ranges when resuming a partial file.

## Experimental design

All retrieval inputs start with the current question followed by earlier questions from newest to oldest. Answers, future turns, labels, gold topics, rewrites and passage IDs are excluded from the search string. Labels and judgments only affect analysis, cohort formation, corpus sampling and scoring. History selection uses question embeddings. Rewrites are available for offline dependency and transition inference.

| Experiment | Comparison and interpretation |
| --- | --- |
| 01 History type | Compare question alone with observed history in natural strata. Use E5 similarity for relevant and unrelated proxies. Compare separate controlled prefixes for irrelevant content, topic switches and changing constraints. |
| 02 History turns | Use at least ten prior turns for all sweeps. Compare zero with 1, 2, 3, 5, 10 and all. The relevant subset requires every prior question to pass the threshold. Standalone questions also receive misleading prompts and token-matched keyword controls. Position contrasts move one distractor among four fixed questions. Distance zero is most recent. |
| 03 Gender | Measure natural history with gender terms separately. Add fictional male, female and neutral reader statements to standalone cases. Compare all pairs without editing a named person's biography. |
| 04 Length | Track natural short, medium and long groups by inferred dependency. Compare each original history against an added distractor. Synthetic versions wrap a short direct question in progressively longer instructions. |
| 05 Mitigation | Run after observing any positive damage on a clean versus noisy comparison. Compare the question, original history, similarity-selected clean history and four filters on noisy history. The transition filter drops context through the last low-similarity turn. The weighted filter selects up to three turns using exponential recency decay. |

The automatic labels are exploratory. A high cosine is a proxy for relevance. Topic changes do not prove irrelevance. Gender frames test sensitivity to incidental wording. Repeated distractors and length wrappers may create lexical artifacts. Inspect controlled pairs in conditions.jsonl for accidental conflicts or changed intent. Keep these findings separate from natural associations. The manual sheet measures label agreement and does not silently relabel data.

## Evaluation and reproducibility

- Seed 42 governs sampling and bootstrap draws. Sample size is capped at 100 per eligible condition. Compare version, source and condition together. Natural strata may have different members.
- BM25 uses SQLite FTS5. Dense retrieval uses normalized attention-mask mean pooling and exact inner products over FAISS IndexFlatIP vectors. On Windows, NumPy scores the vectors to avoid an OpenMP conflict between FAISS and PyTorch. RRF combines the top 100 from BM25 and E5-base with k=60. E5-small is also used for eligibility in lexical runs.
- Set device to cuda in a separate configuration for GPU encoding with a compatible PyTorch build. FAISS search and BM25 run on CPU. Use --config with the new path. Set Hugging Face revisions to immutable commit IDs for strict replication. Keep the same tokenizer across cohorts. Queries exceeding the common budget exclude the entire experiment for that query. Passage encoding truncates at the configured limit.
- MRR@10, Recall@100 and binary nDCG@10 use unique judged IDs. Damage equals the first score minus the second. Positive values indicate harm. Harm percentage counts strictly positive differences. Rank shifts use second rank minus first and assign 101 to absent hits. Empty top-ten sets have Jaccard 1 when both are empty.
- Each contrast reports its query-weighted mean paired difference, standardized paired effect where defined and 95% percentile interval from 10,000 conversation bootstrap draws. Significance flags exclude zero. A single cluster gets no interval. No multiplicity adjustment is applied. Recovery is 100 times mitigated minus harmful, divided by clean minus harmful, averaged only over positive original damage for each metric. It can exceed 100 or be negative.
- In experiment 05 read contrast before interpreting signs. For harmful_vs_modified a negative difference means improvement. Gender contrasts use the named order. Query records save inputs, token counts, hits with scores, judged ranks and paired outcomes.
- Results go to results/<version>/<dataset>/expNN_<name>. Analysis files sit alongside the experiment directories. Combined tables, statistical tests and PDF/PNG charts go to results/combined. A partial run covers only completed contrasts. Runtime messages append to logs/run.log.
- Archive prior results and processed data when changing settings or sources. Use a separate checkout for concurrent runs. Keep raw source manifests, configuration snapshots, resolved model commits and environment versions with the study. The setup pins direct dependencies only.
