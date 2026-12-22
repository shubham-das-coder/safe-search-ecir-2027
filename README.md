# After the Correction ? conversational search and evidence suppression

SAFE-SEARCH at ECIR 2027. The study compares five retrieval methods. A sixth experiment changes the history and measures each method against itself. Every condition includes retrieval, local answer generation and evaluation. The tracked results from earlier four-method runs predate these changes. Do not pool those numbers with new BF16 runs.

## 1. Clone and set up a CUDA machine

Use Git, 64-bit Python 3.12, a recent NVIDIA driver and an NVIDIA GPU supporting **native BF16**. The GTX 1650 does not qualify. The first visible device must support BF16 and fit the model plus inference buffers. All model calls use CUDA BF16, without quantization or lower-precision fallback. Indexing, NumPy BM25 and reporting use the host processor. Internet access is needed for installation and initial downloads.

### Windows PowerShell

```powershell
git clone https://github.com/shubham-das-coder/safe-search-ecir-2027.git
Set-Location safe-search-ecir-2027
nvidia-smi
.\setup.ps1
$py = ".\.venv\Scripts\python.exe"
$cfg = "configs/gpu.yaml"
& $py -m src.main doctor --config $cfg
& $py -m src.download $cfg
& $py -m src.main prepare
& $py -m src.main validate
& $py -m src.main analyze-data
& $py -m src.main build-index
& $py -m pytest -q
```

### Linux Bash

```bash
git clone https://github.com/shubham-das-coder/safe-search-ecir-2027.git
cd safe-search-ecir-2027
nvidia-smi
bash setup.sh
py=.venv/bin/python
cfg=configs/gpu.yaml
"$py" -m src.main doctor --config "$cfg"
"$py" -m src.download "$cfg"
"$py" -m src.main prepare
"$py" -m src.main validate
"$py" -m src.main analyze-data
"$py" -m src.main build-index
"$py" -m pytest -q
```

Both installers request PyTorch 2.8.0 with CUDA 12.8. For CUDA 12.6 use `.\setup.ps1 -Cuda cu126` or `bash setup.sh cu126`. Stop if setup or doctor fails. Check that cuda_available and native_bf16 are true. Run every command from the project root. Keep the shell variables above for later commands.

The default configs/gpu.yaml pins Qwen3-0.6B. The small and rag YAML files are equivalent GPU configurations. To repeat with Qwen3-4B-Instruct-2507, set the config variable to configs/base.yaml before doctor and download, then repeat the experiments separately. The 4B model needs about 8 GB for weights alone. Never change configuration on resume.

Prepare downloads the pinned [ConvRevise release](https://huggingface.co/datasets/mohammed933/ConvRevise/tree/6ab17a1775d47e34ab11477e135756485ba37c5f), checks file hashes and keeps the TopiOCQA subset. Expect 839 train, 431 development and 3,500 test records plus 434,179 passages. Keep dataset/ with results/dataset_manifest.json. Model snapshots and rewrite cache live under .cache/. The [incoming dataset notes](docs/incoming-README.md) are historical.

### Without a GPU: IDA LLM API

`configs/ida.yaml` runs the same experiments with Qwen3.8-27B through the IDA Batch API, using the key in `IDA_LLM_API_KEY`. `configs/ida_topic_thinking.yaml` also enables thinking for topic extraction. The CUDA and BF16 requirements above apply to local runs only. `configs/ida_ministral.yaml` runs Ministral-3-14B-Instruct-2512. See setup, results and limitations for [Qwen3.8-27B](docs/ida-qwen3.8-27b.md) and [Ministral-3-14B](docs/ida-ministral-3-14b.md).

## 2. Run the experiments

Start with five explicit corrections. The second command runs all 431 development questions across all six tiers. With five methods and five conditions this produces 10,775 answer records. Omit --counterfactual for original history alone. No test conversations are included in development.

**PowerShell**

```powershell
& $py -m src.main run --config $cfg --tier Correction --rows 5 --counterfactual
& $py -m src.main run --config $cfg --counterfactual
```

**Bash**

```bash
"$py" -m src.main run --config "$cfg" --tier Correction --rows 5 --counterfactual
"$py" -m src.main run --config "$cfg" --counterfactual
```

| Option | Effect |
|---|---|
| --rows N | Positive limit per method, applied after tier filtering in file order. Only for run. Omitting selects all matching rows. |
| --tier Correction | Optional run filter. Other choices are Follow-up, Self-repair, "Value revision", Return-1 and Return-2+. The first 50 unfiltered rows have no stale labels. |
| --method contrastive | Select one of the five names below. Omit for all methods. |
| --penalty 0.5 | Suppression weight between 0 and 1. Use 0 to check that contrastive reproduces correction_aware. |
| --top-k 5 | Number of positive-score passages supplied to the reader, from 1 to 10. Retrieval metrics remain fixed. |
| --answer-tokens 128 | Answer generation limit from 1 to 1024. |
| --counterfactual | Add four history variants for every selected method. |

### What changes between methods

1. **raw_query** searches the current question verbatim.
2. **full_history** uses a standalone rewrite from the full conversation.
3. **recent_history** uses only the latest two exchanges for rewriting.
4. **correction_aware** prompts the rewriter to preserve the latest correction and restore earlier topics when requested.
5. **contrastive** reuses the exact correction-aware positive rewrite. A separate call identifies up to two rejected topics and their one-based turn positions. BM25 scores the positive query and each rejected topic over the whole corpus. Each document loses the strongest normalized negative match multiplied by the penalty and the maximum positive score. Scores are floored at zero. Missing or invalid negative output leaves the positive ranking unchanged. The model never sees gold or stale IDs.

For example, a subway question rejecting Ancient Egypt and One World Trade Center may penalize both rejected topics. A mistaken positive rewrite can still miss the subway. Use generated_queries.jsonl and topics.json to audit this. The comparison with correction_aware isolates the effect of suppression.

Rewrites use 2,048 input tokens, dropping oldest complete exchanges, with 64 generated tokens and a raw-question fallback on invalid format or truncation. Topic extraction uses 2,048 input and 128 output tokens. All generation is greedy with thinking disabled. The common reader sees the original question, history from the current condition and ranked excerpts. It drops older turns at a 1,024-token history prompt budget and shortens excerpts from 1,500 characters each to fit 3,072 input tokens. It skips generation when there is no positive evidence. The raw method skips rewriting only.

### Sixth experiment ? change the history

Keep the current question and labels fixed. Use the same original predicted groups for all methods. Remove the earliest rejected topic (drop_first), the second (drop_second), both available groups (drop_both), or every exchange (empty). Each group can span multiple turns. Recompute negative queries from each modified history. The reader also gets the modified history, so answer changes reflect both retrieval and reader context. Raw retrieval should stay constant.

An absent group produces an unchanged control. The detailed file retains every pair. The summary excludes unchanged histories and missing judgments. With one group, drop_both duplicates drop_first. Do not pool conditions. Predictions can remove useful context, and deleting history can make a question ambiguous. Interpret these as sensitivity tests.

## 3. Reproduce the predefined cohorts and held-out evaluation

Smoke uses ten development rows. Pilot uses up to 50 jointly judged Follow-up then Correction rows. Dev200 uses 69 Follow-up, 87 Correction and 22 each from Return-1 and Return-2+. Sampling uses seed 42. Run the following commands as separate steps. Save the pilot directory printed in the log. Inspect pilot_decision.json, retrieval scores, extraction errors and fallbacks before freezing. The pilot screen is descriptive. Use the exact paths printed by the commands in place of PILOT_DIR and FREEZE_FILE.

**PowerShell**

```powershell
& $py -m src.main smoke --config $cfg --counterfactual
& $py -m src.main pilot --config $cfg --counterfactual
& $py -m src.main dev200 --config $cfg --counterfactual
& $py -m src.main freeze --config $cfg --counterfactual --reviewed --run PILOT_DIR
& $py -m src.main full --config $cfg --counterfactual --frozen FREEZE_FILE
```

**Bash**

```bash
"$py" -m src.main smoke --config "$cfg" --counterfactual
"$py" -m src.main pilot --config "$cfg" --counterfactual
"$py" -m src.main dev200 --config "$cfg" --counterfactual
"$py" -m src.main freeze --config "$cfg" --counterfactual --reviewed --run PILOT_DIR
"$py" -m src.main full --config "$cfg" --counterfactual --frozen FREEZE_FILE
```

Alternatively, after setup and model download, `.\run_pilot.ps1 -Config $cfg` or `bash run_pilot.sh "$cfg"` runs preparation, checks, smoke and pilot. Do not repeat those stages unnecessarily. Freeze requires a completed five-method pilot. Repeat the same model and experimental options at pilot, freeze and full. The held-out protocol retains the original four target tiers, 2,659 eligible test questions outside development conversations. Select settings on development only.

## 4. Inspect, resume and reproduce

Each run prints its timestamped directory under results/. The original condition is at the root. Each variant has a separate subdirectory. A root COMPLETE file marks the entire run. STAGE_COMPLETE marks one condition only.

- inputs.jsonl and topics.json record the exact dialogue, removed turns for variants, extracted groups and errors. Topic extraction runs when required.
- generated_queries.jsonl and retrieval_results.jsonl contain rewrites, fallbacks and BM25 rankings. answers.csv and answers.jsonl contain answers and evidence IDs, with exact excerpts and history in JSONL. Join by method and query_id within a condition.
- answer_summary.json counts generated, abstained, truncated, empty or no_evidence outcomes. These do not establish correctness. Passage labels are not reference answers.
- summary.csv, per_query_metrics.csv, paired_deltas.csv, transition_analysis.csv, examples.jsonl, analysis.md, results.tex and figures cover retrieval. GoldHit@5 and StaleHit@5 measure labeled hits. SafeGold@5 requires gold without labeled stale evidence. StaleBeforeGold@5 checks whether stale appears first within five. MRR@10 measures reciprocal gold rank. Unjudged cases are excluded per metric.
- Positive paired improvements favor contrastive in five-method runs. The historical four-method comparison favors correction_aware. Intervals use 2,000 paired conversation bootstrap samples with seed 42.
- counterfactual.csv gives variant minus original changes with eligible counts and intervals. Rates are percentage points, MRR is unscaled. A positive stale-hit change means more stale hits. The answered measure counts only finished generated answers. counterfactual_pairs.csv includes removed indices and exact answer-text changes.
- manifest.json, hardware.json, execution.log and checkpoint.sqlite record provenance and progress. To resume, repeat the original command with exactly the same options plus `--resume INTERRUPTED_DIR` pointing to the root. Changed source, data or model settings require a new run.
- To regenerate reports from a completed run, use `& $py -m src.main evaluate --run RUN_DIR` in PowerShell or `"$py" -m src.main evaluate --run RUN_DIR` in Bash. The analyze and report commands are aliases. These reuse saved rankings and answers, without new inference.
