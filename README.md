# When Saying No Makes It Worse

## Experiment 26

[Full-population comparison](paper/exp26/README.md) evaluates adaptive depth and fixed one-turn retrieval on all 1,239 ConvRevise test corrections. With Experiments 20 and 21 and the original indexes available, run `.\.venv\Scripts\python -X utf8 -u -m research.exp26`. Rankings and per-question measurements are stored in results/exp26/full. The report includes the 448 originally parsed cases and the 791 previously unparsed cases separately.

## Experiments 21–25

See [adaptive history, transfer and replication](paper/ADAPTIVE.md) for results, methods and limitations. Start from the completed original, paper and transfer studies, including local rankings, CANARD runs, models and indexes. Use the existing environment and Windows tar with 7z support. No new Python dependency is needed.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -X utf8 -u -m research.adaptive_study 2>&1 | Tee-Object -FilePath adaptive.log
& $py -X utf8 -m research.adaptive_verify
```

The first command runs tests, smoke, development selection, MANtIS download and validation, frozen retrieval, reporting, timings and verification. Repeat to resume. Use `& $py -X utf8 -u -m research.adaptive_study --report` to rebuild from complete local rankings. Keep the manifests, scores and timing checkpoints. The full outputs live in results/exp21 through exp25 under full, with tables and figures in paper/exp21 through exp25. Per-question files reference the original runs by ID. Only the new development top-one and external searches need additional ranking arrays. Keep conversation text local. Experiment 10 remains deferred.

## Experiments 18–20

See [history selection and transfer](paper/TRANSFER.md), [turn budgets](paper/exp18/README.md), [cross-dataset evaluation](paper/exp19/README.md) and [semantic extraction](paper/exp20/README.md). With the earlier full runs and indexes available, run `.\.venv\Scripts\python -X utf8 -u -m research.transfer_study --download` from the repository root. The extension stores raw runs separately under results/exp18 through results/exp20 and excludes Experiment 10.

## Paper analysis and Experiment 17

Start with the [study draft](paper/STUDY.md), [retrieval comparisons](paper/RESULTS.md) and [reproduction and annotation instructions](paper/PROTOCOL.md). The paper extension evaluates targeted whole-turn deletion, a learned turn selector, T5-CANARD, and relevance-protected reranking. It reads the original full runs and writes separate reports in `paper/`. Experiment 10 remains deferred. The original study command below does not run the extension.

## Original study

Measuring the retrieval cost of explicit user corrections in conversational search. SAFE-SEARCH at ECIR 2027 research workspace. The title states a hypothesis. Results can go in either direction.

## Windows 11

Use 64-bit PowerShell from this folder. The existing workspace has a local Python 3.11.12 runtime. On a fresh machine with uv and curl.exe, create the environment once.

```powershell
Set-Location E:\safe-search-ecir-2027
$env:UV_PYTHON_INSTALL_DIR="$PWD/.runtime"
$env:UV_CACHE_DIR="$PWD/.cache/uv"
uv venv --python 3.11.12 --seed .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

On the existing machine skip environment creation. Every command below uses the project interpreter. For the complete study, including download, validation, indexing, development selection, sample, full and reports, run this single command.

```powershell
.\.venv\Scripts\python.exe -u -m research.study
```

Run it again to resume. Do not run two writers against the same outputs. Internet access is needed only for installation and fetching static assets. No remote inference, generative models, fine-tuning or hosted search. Keep the machine awake during dense indexing. Allow tens of GB of disk space. The two full dense passes can take hours.

## Individual steps

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m research.pipeline download
& $py -m research.pipeline validate
& $py -m unittest -v
& $py -m research.smoke
& $py -u -m research.pipeline index --systems bm25
& $py -u -m research.pipeline index --systems e5 bge
& $py -u -m research.pipeline all --mode sample
& $py -u -m research.pipeline all --mode full
& $py -m research.check_runs sample
& $py -m research.check_runs full
& $py -m research.pipeline report --mode sample
& $py -m research.pipeline report --mode full
```

Use `run` for existing indexes. Select one or more experiments, retrievers and sources. Experiment 6 reuses 1 through 5. The loop below runs each experiment individually.

```powershell
1..8 | ForEach-Object { & $py -u -m research.pipeline run --mode full --exp $_ }
& $py -u -m research.pipeline run --mode sample --systems bm25 --exp 1 2 --sources coral
& $py -m research.check_runs full bm25
& $py -u -m research.pipeline all --mode sample --systems e5 hybrid bge
& $py -u -m research.pipeline all --mode full --systems e5 hybrid bge
```

The smoke test uses 105 temporary documents to exercise all four search paths independently of research outputs. The study always uses the complete corresponding source corpus, including in sample mode. To resume a particular dense index, use e.g. `& $py -u -m research.indexing e5 orquac`. Interrupted downloads retain .part files. Dense indexing flushes float32 embeddings after each 1,024 documents, then writes a CPU FAISS IndexFlatIP. Sparse builds restart at the source boundary. Experiment progress is checkpointed every 50 source questions. Completed source runs skip automatically. Preserve results/frozen and results/protocol.json across restarts. After protocol changes, archive the entire results directory and any affected indexes before starting again. Use a fresh checkout for independent studies.

## Assets and validation

[ConvRevise](https://huggingface.co/datasets/mohammed933/ConvRevise) is distributed under CC BY-NC-SA 4.0. Observe its terms and those of the underlying corpora. The download module pins the dataset and both model revisions. assets.json records SHA-256 digests. Original UTF-8 JSONL files are retained byte for byte in data/benchmark and data/corpus. The validator checks split and tier counts, document IDs within each source, ordering, missing fields, repeated text and questions, duplicate annotations, missing references, gold–stale overlap and cross-split conversation overlap. Repeated question text in different contexts is retained.

Sampling uses seed 42 and source × tier strata, with one question per nonempty stratum then allocation by largest deficit from proportional representation. The sample is drawn from test and is a pipeline check. The full run contains those same questions. Development corrections alone determine penalty weights. Test passage labels enter integrity checks and evaluation only. The clean input projection exposes question, history, ID, conversation, tier and source. Retrieval receives text and the chosen source. review.json is for post-retrieval reporting only.

## Retrieval protocol

See config.yaml. The question follows chronological user and assistant text, separated by newlines between turns. Left truncation retains the current question. Sparse inputs use the last 512 whitespace words before bm25s tokenization, lowercasing and English stopword filtering through the index vocabulary. Documents use complete title, section and body. BM25 uses Lucene scoring with k1 1.2 and b 0.75. Ties use corpus position. Dense encoders use 512 tokens including instructions and special tokens, right truncation for passages, L2 normalization and CPU inner-product search. [E5](https://huggingface.co/intfloat/e5-small-v2) uses query and passage prefixes and masked mean pooling. [BGE](https://huggingface.co/BAAI/bge-small-en-v1.5) uses the English retrieval instruction for queries, plain passages and CLS pooling. Hybrid fuses BM25 and E5 top 100 lists by summing 1/(60 + one-based rank) and retains 100. Pool rescoring recomputes both component rankings within the common set, suppressing nonpositive contributions.

The GTX 1650 configuration uses one encoder at a time, CUDA autocast, document batches up to 16, query batches up to 8, length sorting inside checkpoints and four CPU threads. Online single-query searches use one input. Memory failures halve batches and fall back to CPU at size one. Set device to cpu before starting a new protocol for CPU-only encoding. Hardware-dependent floating-point ties can vary.

## Experiments

1. Frozen regular expressions identify bounded rejections, including lists, and retain the intended text. Reject unresolved pronouns, ambiguous boundaries and residual negation. Compare original and deletion with identical history. A politeness control matches whitespace word count where possible. Inspect results/dev and results/full for reasons, coverage and stratified manual.json. No claim of human validation is implied.
2. Cross query form with history present or absent. History amplification is the explicit minus implicit difference with history less the same difference alone. Positive values mean amplification.
3. Synthetic reminders hold the final explicit query fixed. Three parenthetical reminders in recent user turns substitute a short referential expression or the first eligible rejected phrase. Existing literal mentions are excluded. Counts measure exact strings, not paraphrases. The surrounding history can still carry semantic evidence. Review the saved edited histories before drawing substantive conclusions.
4. Compare the latest extractable historical correction with its deletion. Preserve answers and all subsequent turns. Lag one means the immediately previous question. Check all stale passages for content-word agreement and report a separately reviewed subset. Only final questions have judgments. No recovery curve is identifiable.
5. Unmodified Correction, Self-repair and Value revision with history. Report descriptive means, failure (no gold hit), and linear associations adjusted for source, question words, prior turns and stale count. Rank-deficient models produce null coefficients. No causal interpretation.
6. Share exact rankings from experiments 1–5 by hard link or copy. Compare conditions by system and source. Matched-set checks and direct paired comparisons against BM25 on experiment 5 are in aggregate.json. A single system cannot identify architecture effects.
7. The original top 100 form a fixed pool. Min–max normalize each score vector independently, mapping constants to zero. Score the history plus intended query minus lambda times H times the standalone rejection score. H is the maximum across prior user–answer turns, zero for empty history. Dense H clips cosine to [0,1], BM25 scores turns locally and uses s/(1+s), and hybrid divides turn RRF by its theoretical maximum. A mean ablation replaces max. Fixed removes H. removal_pool sets lambda to zero. removal_end retrieves anew and has its own candidate recall. Unparseable inputs preserve raw rankings. Select lambda per source and system over 0 through 1 by 0.1 on eligible development Corrections only. Minimize exposure at 10 subject to MRR at 10 at least 98% of the zero-penalty intended baseline, breaking ties toward smaller weights. The constraint applies to development only.
   
   [E-SENS, section 3](https://aclanthology.org/2026.groundlm-1.28/) uses normalized original score minus beta times normalized trap score. esens_rules uses the published 0.2 checkpoint. Rule-based trap extraction replaces model rewriting. History concatenation, lexical and hybrid scores are adaptations. This is not an exact reproduction of published results.
8. Track extracted topics in chronological order. Deactivate a topic when its content terms recur in a positive user intent. Rejection can activate it again. Compare original, persistent (reactivation disabled) and aware on the same original pool. For multiple topics use the largest history-weighted penalty per document. Distinguish automatic matches from verified returns. Ordinary return effectiveness cannot establish recovery of previously rejected topics.

## Measures and outputs

Binary relevance uses gold passage IDs. Other documents are unjudged. Reciprocal rank is zero beyond 10. Recall divides by all gold IDs, Hit indicates any gold, and nDCG uses log2(rank+1) discounts. At each of 1, 5, 10 and 20, stale exposure is the labelled stale count divided by K, stale hit indicates any such document, and weighted exposure divides discounted stale mass by all top-K discount mass. Null and empty lists are unassessed unless explicitly confirmed empty. Coverage is the annotated fraction. Candidate recall uses rank 100.

Pooled estimates weight questions equally. Source macros average available source means. Effects are paired mean changes and relative changes against a nonzero comparator. Exposure, stale hit and MRR at 10 use 10,000 conversation-cluster bootstrap draws and two-sided paired cluster sign flips, seed 42. Holm correction covers tests within each experiment across available systems. Regenerate reports after adding systems. Intervals are unadjusted percentile intervals. One cluster yields no inference. Spearman correlation over the four repeated conditions is descriptive. A null effect or missing comparison is not evidence of equivalence.

- results/validation.json contains checks and counts. results/frozen holds development curves.
- results/exp01 through exp08 contain mode/system/source/condition chunks with original and transformed inputs, scores, document IDs, metrics and per-query CSV exports. done.json records joint execution seconds and peak allocated CUDA MiB. Do not sum shared times across experiments. Baseline ms records the original search cost even for reused results. Reranking ms includes shared computation and generator overhead and is descriptive.
- Each experiment has summary.csv, aggregate.json, paired.csv where applicable, table.tex, heatmaps and interval figures where estimable, in PDF and 300-DPI PNG. results/sample/report.md and results/full/report.md consolidate the available evidence. verified.json is written by check_runs.
- .cache/exploratory on the original machine holds a superseded first run. Inspection exposed clause spillover, reproduced on development histories. The stricter guard was frozen before rerunning. This makes the analysis exploratory. No test judgments were used to tune weights. Independent replication and human review of extraction precision are needed before publication.
