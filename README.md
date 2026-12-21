# After the Correction: Can a Training-Free Rewriter Reduce Stale Evidence in Conversational Search?

SAFE-SEARCH at ECIR 2027 · Conversational retrieval and answer generation with ConvRevise TopiOCQA. The [incoming README](docs/incoming-README.md) is archived verbatim. Its older protocol and commands are superseded.

## Run conversational RAG

After setup and model download, try two questions on the local GPU, then omit the limit for all 431 development questions across all six tiers.

```powershell
.\.venv\Scripts\python.exe -m src.main run --config configs/gpu.yaml --rows 2
.\.venv\Scripts\python.exe -m src.main run --config configs/gpu.yaml
```

Without --config, run uses configs/rag.yaml (Qwen3-0.6B, automatic GPU or CPU). Other commands retain configs/base.yaml. To force CPU use configs/small.yaml. On Linux use .venv/bin/python. The positive --rows limit selects the first N questions in file order, shared by all methods. A prefix is a functionality check and can be unrepresentative. Use --method correction_aware for one method. The named smoke, pilot, dev200 and reviewed full experiments retain their predefined cohorts. All now generate answers, including raw_query, which skips rewriting only. Keep the test split separate and follow the freeze procedure below.

The same local model answers the original question for every method. The reader sees recent history and up to --top-k 5 positive-score BM25 passages (range 1?10). It never receives the rewrite or relevance labels. History drops oldest exchanges first at a 1024-token prompt budget. Passage excerpts start at 1500 characters each and shrink together to fit 3072 input tokens. Greedy answer decoding uses --answer-tokens 128 by default (range 1?1024). These options do not change the ten stored retrieval ranks. Repeat options for pilot, freeze and full.

Each timestamped results directory includes

- **answers.csv** for comparing questions, search queries, answers, status and passage IDs by method.
- **answers.jsonl** for the exact history and evidence excerpts supplied to the reader, ranks, scores, token counts, prompt hashes and answer text. Join to per_query_metrics.csv by method and query_id.
- **answer_summary.json** for per-method counts. Generated text can be wrong. An explicit UNANSWERABLE is marked abstained. With no positive hits the reader is skipped and status is no_evidence. Empty and truncated outputs are flagged separately. The dataset has passage judgments without current-turn reference answers, so these counts do not measure correctness or faithfulness.
- **checkpoint.sqlite** for progress. Repeat the command with identical options and --resume followed by the interrupted directory. Each completed answer is committed individually. COMPLETE appears after analysis and exports succeed. Old retrieval-only runs remain readable with evaluate. Rerun generation to obtain answers.

## Reproduce development

Run from the repository root with 64-bit CPython 3.12. Use the venv interpreter explicitly. The package checks both prefix and executable path. Setup scripts automate venv creation and installation. Windows uses the exact local lock. Linux resolves platform-specific dependencies from requirements.txt. Allow several GB of disk and RAM for the small model. The project keeps weights under .cache/models and requires an explicit download before inference.

### Linux

```bash
bash setup.sh
.venv/bin/python -m src.download configs/gpu.yaml
bash run_pilot.sh configs/gpu.yaml
```

### Windows PowerShell

```powershell
.\setup.ps1
.\.venv\Scripts\python.exe -m src.download configs/gpu.yaml
.\run_pilot.ps1 -Config configs/gpu.yaml
```

The last command performs all data stages, tests and both development runs including evaluation, plots and tables. Stop here for review. The explicit GPU configuration uses Qwen3-0.6B with FP16 on cuda:0 and batch size one. It fails if CUDA is unavailable. For CPU use configs/small.yaml instead, with four threads and batches of five. No run changes device or model mid-experiment. The default configs/base.yaml selects Qwen3-4B-Instruct-2507 with automatic device selection and batch size one. To choose it, explicitly download with the alternate command below and pass configs/base.yaml in place of configs/gpu.yaml throughout. Allow at least 8 GB for FP16 weights alone and about twice that for FP32. On a GTX 1650 with a recent driver, setup requests the CUDA 12.6 PyTorch wheel (2.9 GB on Windows). Run setup.ps1 with -CpuOnly to skip CUDA selection on fresh Windows installations. The lock file records the portable torch version and setup selects the local CUDA build. With CUDA-enabled PyTorch 2.8.0, auto selects cuda:0. Use device cpu to force CPU. Optional CUDA quantization requires compatible accelerate and bitsandbytes packages and quantization set to 4 or 8. Check free memory before use. Other compatible chat models need a pinned Hub commit, local safetensors, a compatible chat template and the same YAML keys.

## Manual installation and stages

These are alternatives to the scripts for the GTX 1650 configuration. Run the final 4B download line only when choosing that model.

### Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt torch==2.8.0+cu126 --extra-index-url https://download.pytorch.org/whl/cu126
.venv/bin/python -m pip check
.venv/bin/python -m src.main doctor
.venv/bin/python -m src.main prepare
.venv/bin/python -m src.main validate
.venv/bin/python -m src.main analyze-data
.venv/bin/python -m src.main build-index
.venv/bin/python -m pytest -q
.venv/bin/python -m src.download configs/gpu.yaml
.venv/bin/python -m src.main smoke --config configs/gpu.yaml
.venv/bin/python -m src.main pilot --config configs/gpu.yaml
.venv/bin/python -m src.download configs/base.yaml
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt torch==2.8.0+cu126 --extra-index-url https://download.pytorch.org/whl/cu126
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m src.main doctor
.\.venv\Scripts\python.exe -m src.main prepare
.\.venv\Scripts\python.exe -m src.main validate
.\.venv\Scripts\python.exe -m src.main analyze-data
.\.venv\Scripts\python.exe -m src.main build-index
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m src.download configs/gpu.yaml
.\.venv\Scripts\python.exe -m src.main smoke --config configs/gpu.yaml
.\.venv\Scripts\python.exe -m src.main pilot --config configs/gpu.yaml
.\.venv\Scripts\python.exe -m src.download configs/base.yaml
```

## Repeat the 200-query development experiment

After setup and the development pipeline above, run the following command for your platform. The sample contains 69 Follow-up, 87 Correction, 22 Return-1 and 22 Return-2+ queries, all jointly judged. This includes earlier pilot queries. The run uses all four methods and the complete corpus. It keeps the dataset unchanged. Only the standard 50-query pilot can be used for freezing.

```bash
.venv/bin/python -m src.main dev200 --config configs/gpu.yaml
```

```powershell
.\.venv\Scripts\python.exe -m src.main dev200 --config configs/gpu.yaml
```

## Individual methods, recovery and reports

Each invocation creates a timestamped directory under results. Replace RUN with a completed run path and INTERRUPTED with an unfinished four-method pilot path. To resume a single method also repeat its --method flag. Reanalysis commands each regenerate scores, paired analysis, tables and figures in a new sibling directory from the saved retrieval rankings. They do not load model weights.

### Linux

```bash
.venv/bin/python -m src.main pilot --config configs/gpu.yaml --method correction_aware
.venv/bin/python -m src.main pilot --config configs/gpu.yaml --resume INTERRUPTED
.venv/bin/python -m src.main evaluate --run RUN
.venv/bin/python -m src.main analyze --run RUN
.venv/bin/python -m src.main report --run RUN
```

### Windows PowerShell

```powershell
.\.venv\Scripts\python.exe -m src.main pilot --config configs/gpu.yaml --method correction_aware
.\.venv\Scripts\python.exe -m src.main pilot --config configs/gpu.yaml --resume INTERRUPTED
.\.venv\Scripts\python.exe -m src.main evaluate --run RUN
.\.venv\Scripts\python.exe -m src.main analyze --run RUN
.\.venv\Scripts\python.exe -m src.main report --run RUN
```

## Review gate

Review a completed four-method pilot, including fallbacks and mappings. Replace PILOT with that directory and FROZEN with the exact JSON path printed by freeze. Only issue these commands after review. Full rejects drift in the selected IDs, dataset, model files, runtime settings, code or retrieval specification. Resume full by adding --resume INTERRUPTED to the same full command. Do not use test results to tune the protocol.

### Linux

```bash
.venv/bin/python -m src.main freeze --config configs/gpu.yaml --run PILOT --reviewed
.venv/bin/python -m src.main full --config configs/gpu.yaml --frozen FROZEN
```

### Windows PowerShell

```powershell
.\.venv\Scripts\python.exe -m src.main freeze --config configs/gpu.yaml --run PILOT --reviewed
.\.venv\Scripts\python.exe -m src.main full --config configs/gpu.yaml --frozen FROZEN
```

## Second model and complete evaluation

Use the preceding review gate for Qwen3-0.6B. For Qwen3-4B-Instruct-2507 use the same environment and dataset on a machine with sufficient memory. The default 4B configuration will exceed the GTX 1650's 4 GB of VRAM. Each full run evaluates all four methods on all 2,659 eligible test queries across the four chosen tiers. The remaining 841 test queries belong to other tiers. Review both models' development results and freeze both configurations before viewing held-out results. Use each model's own pilot directory and freeze file. Rerun the pilot if source code has changed.

### Linux

```bash
.venv/bin/python -m src.download configs/base.yaml
bash run_pilot.sh configs/base.yaml
.venv/bin/python -m src.main dev200 --config configs/base.yaml
# After review, replace PILOT4B and FROZEN4B with the corresponding paths.
.venv/bin/python -m src.main freeze --config configs/base.yaml --run PILOT4B --reviewed
.venv/bin/python -m src.main full --config configs/base.yaml --frozen FROZEN4B
```

### Windows PowerShell

```powershell
.\.venv\Scripts\python.exe -m src.download configs/base.yaml
.\run_pilot.ps1 -Config configs/base.yaml
.\.venv\Scripts\python.exe -m src.main dev200 --config configs/base.yaml
# After review, replace PILOT4B and FROZEN4B with the corresponding paths.
.\.venv\Scripts\python.exe -m src.main freeze --config configs/base.yaml --run PILOT4B --reviewed
.\.venv\Scripts\python.exe -m src.main full --config configs/base.yaml --frozen FROZEN4B
```

Windows GPU development runs were verified with Qwen3-0.6B. Linux execution, 4B inference and complete held-out runs remain unverified.

## Data and design

[ConvRevise release](https://huggingface.co/datasets/mohammed933/ConvRevise/tree/6ab17a1775d47e34ab11477e135756485ba37c5f) supplies the benchmark train, dev and test files and corpus/topiocqa.jsonl. The downloader checks Hub Git or LFS hashes before conversion. Only source topiocqa with eval_set equal to the split plus _topiocqa is retained. Shared benchmark downloads are transient. The four UTF-8 files in dataset contain 839, 431, 3500 and 434179 records respectively. Source IDs, labels, questions, historical answers and passage content are preserved. See results/dataset_manifest.json, validation_report.json and dataset_statistics.json. Conversation length includes the current question. Word counts use whitespace. Validation reports problems without editing records and blocks runs on integrity errors.

Sampling starts from sorted IDs with seed 42. Smoke takes ten dev queries across the four target tiers. Pilot draws up to 50 jointly judged Follow-up queries, filling from Correction. Smoke may overlap pilot. Full includes every mapped, judged query in each target tier outside development conversations. Follow-up tests persistence, Correction immediate revision, Return-1 a return to the prior topic and Return-2+ a return after multiple changes. Return misses require manual diagnosis.

The four methods are raw_query, full_history (primary reference), recent_history (last two exchanges) and correction_aware. See src/prompting.py for exact instructions. Only historical question and answer text and the current question enter the JSON payload. Both long contexts lose the same oldest complete pairs until both rendered prompts fit 2048 tokens. Greedy decoding uses up to 64 new tokens, one call per uncached rewrite, with thinking disabled. Structural failures fall back to the original question and remain scored. These checks cannot establish semantic validity.

The memory-mapped BM25 index uses title, section and text, Unicode lowercase word tokens, repeated query terms, log(1 + (N − df + 0.5)/(df + 0.5)), k1 = 1.2 and b = 0.75. Ties include zero-score passages and use ascending official IDs. The index key includes code, parameters and corpus hash. SQLite stores rewrites by model settings and rendered input IDs, with a separate transactional run checkpoint. Only uncommitted work can require repeating inference.

## Reading results

The manifest records selection, revisions, preprocessing and hashes. Inspect generated_queries.jsonl, retrieval_results.jsonl, per_query_metrics.csv, summary.csv, paired_deltas.csv, transition_analysis.csv, examples.jsonl, pilot_decision.json, analysis.md, execution.log, results.tex and the PNG/PDF figures. COMPLETE marks successful output. Keep the dataset and provenance file together.

First gold and stale ranks g and s are infinite on misses (null in per-query exports). StaleHit@5 uses s ≤ 5 on stale-judged records. GoldHit@5 uses g ≤ 5 on all gold-judged records and separately on jointly judged records. MRR@10 averages 1/g over gold judgments with zero on misses. StaleBeforeGold@5 requires s ≤ 5 and s < g. SafeGold@5 requires g ≤ 5 and s > 5. Both require joint judgments. Missing scores are excluded, with counts by metric. Hit rates are percentages. Positive paired improvements favor correction_aware, in percentage points or native MRR units. Within each tier and metric, 2000 seed-42 draws resample eligible conversations with replacement, recomputing the query-weighted paired mean. Intervals use percentile endpoints 2.5 and 97.5. Small cluster counts can produce uninformative intervals.

The 50-query feasibility screen requires at least five full_history stale hits, three net stale removals and at most one net gold loss. Smaller pilots have no pass criterion. This descriptive screen does not establish effectiveness or equivalence. Unlabelled stale evidence may remain. Answer generation outcomes are reported separately from retrieval metrics.
