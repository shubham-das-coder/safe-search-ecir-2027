# After the Correction ? conversational search and evidence suppression

SAFE-SEARCH at ECIR 2027. The study compares five retrieval methods. A sixth experiment changes the history and measures each method against itself. Every condition includes retrieval, answer generation via the selected backend and evaluation. The tracked results from earlier four-method runs predate these changes. Do not pool those numbers with new BF16 runs.

## 1. Clone and set up a CUDA machine

Use Git, 64-bit Python 3.12, a recent NVIDIA driver and CUDA-enabled PyTorch.
Choose the inference configuration before setup. Keep it unchanged through
pilot, freeze and full evaluation.

| Mode | Configuration | E1-E6 model calls | E7-E9 replay |
|---|---|---|---|
| Local (default) | `configs/gpu.yaml` or `configs/base.yaml` | First visible GPU, native BF16, no quantization | Local CUDA |
| IDA | `configs/ida.yaml`, `configs/ida_topic_thinking.yaml` or `configs/ida_ministral.yaml` | Remote IDA API, server controls hardware and precision | Local CUDA |

Local mode needs enough memory for the index, model and inference buffers.
IDA needs only the tokenizer and index locally. A GTX 1650 supports IDA mode
and replay but lacks native BF16 for local generation. Both modes keep
numerical indexing, BM25, suppression, ranking, retrieval metrics and bootstrap
sampling on CUDA without CPU fallback. The host handles text, metadata, file
access and orchestration. Bootstrap intervals can differ from historical runs.

### Windows PowerShell

```powershell
git clone https://github.com/shubham-das-coder/safe-search-ecir-2027.git
Set-Location safe-search-ecir-2027
nvidia-smi
$cfg = "configs/gpu.yaml"  # or configs/ida_topic_thinking.yaml
.\setup.ps1 -Config $cfg
$py = ".\.venv\Scripts\python.exe"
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
cfg=configs/gpu.yaml  # or configs/ida_topic_thinking.yaml
bash setup.sh cu128 "$cfg"
py=.venv/bin/python
"$py" -m src.main doctor --config "$cfg"
"$py" -m src.download "$cfg"
"$py" -m src.main prepare
"$py" -m src.main validate
"$py" -m src.main analyze-data
"$py" -m src.main build-index
"$py" -m pytest -q
```

Both installers request PyTorch 2.8.0 with CUDA 12.8. For CUDA 12.6 use `.\setup.ps1 -Cuda cu126 -Config $cfg` or `bash setup.sh cu126 "$cfg"`. Stop if setup or doctor fails. Check cuda_available in both modes and native_bf16 for local inference. Run every command from the project root. Keep the shell variables above for later commands.

The default configs/gpu.yaml pins Qwen3-0.6B. The small and rag YAML files are equivalent GPU configurations. To repeat with Qwen3-4B-Instruct-2507, set the config variable to configs/base.yaml before doctor and download, then repeat the experiments separately. The 4B model needs about 8 GB for weights alone. Never change configuration on resume.

Prepare downloads the pinned [ConvRevise release](https://huggingface.co/datasets/mohammed933/ConvRevise/tree/6ab17a1775d47e34ab11477e135756485ba37c5f), checks file hashes and keeps the TopiOCQA subset. Expect 839 train, 431 development and 3,500 test records plus 434,179 passages. Keep dataset/ with results/dataset_manifest.json. Model snapshots and rewrite cache live under .cache/. The [incoming dataset notes](docs/incoming-README.md) are historical.

### IDA inference

Set `IDA_LLM_API_KEY` in the environment before starting inference. The
doctor command checks CUDA and reports key presence without contacting IDA.
The supplied URLs use HTTP. Use them only over a trusted protected connection
or configure the approved HTTPS endpoint before sending prompts or credentials.
IDA mode sends model prompts and evidence to the configured service.
There is no automatic switch between local and remote generation.

Choose `configs/ida.yaml` for Qwen, `configs/ida_topic_thinking.yaml` for Qwen
with thinking during topic extraction, or `configs/ida_ministral.yaml` for
Ministral. See [Qwen results](docs/ida-qwen3.8-27b.md) and
[Ministral results](docs/ida-ministral-3-14b.md).

## Complete six-tier test evaluation

For all 3,500 TopiOCQA test questions, add `--all-test-tiers --counterfactual`
to each of the pilot, freeze and full commands below, using the same config
throughout. Use either inference mode. The pilot still uses development questions.
Review it before freezing. The default four-tier test protocol covers 2,659
questions. The expanded test also includes 608 Self-repair and 233 Value
revision questions. Report these protocols separately.

Expect 17,500 answer rows per history condition and 87,500 across the five
conditions. Verify all test IDs are present once per method per condition.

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

## E7-E9 | Retrieval experiments using saved queries

These CUDA experiments reuse the original-history contrastive rewrites and rejected
topics from a completed E1-E6 run. They require the prepared corpus and project
environment. They make no model calls and generate no new answers. Replay requires a CUDA-enabled PyTorch build and a visible GPU. Pass the completed local or IDA run directory to `--run`. No API key is needed for replay. Use a development selection from the same backend and model for test replay.

### Run on development data

Use the project Python interpreter from the repository root. In PowerShell:

```powershell
$py = ".venv/Scripts/python.exe"
& $py -m src.suppression --run results/convrevise_dev_run_bm25_Qwen3.8-27B-topicthink_seed42_20261222T113703008688Z
& $py -m src.suppression --run results/convrevise_dev_run_bm25_Ministral-3-14B-Instruct-2512_seed42_20261222T174743987067Z
```

In Bash, replace `& $py` with `.venv/bin/python`. Each invocation creates a
new timestamped results directory and prints its path. Use all 431 development
questions for selection. Keep each model's selection separate.

### How the methods work

- **E7 (fixed penalty sweep)** repeats E5 with penalties 0, 0.05, 0.1, 0.2,
  0.3, 0.4, 0.5, 0.75 and 1. Only settings that maintain or improve overall
  GoldHit@5 relative to zero are eligible. Maximize SafeGold@5, breaking ties
  by higher GoldHit@5, lower StaleHit@5 and then smaller penalty.
- **E8 (selective suppression)** uses the selected penalty. Only words unique
  to the rejected topic contribute negative BM25 evidence. If the two queries
  share words, a passage must contain at least one shared word to be penalized.
  For "Apollo 12" versus "Apollo 13", neither "Apollo" alone nor an isolated
  "13" qualifies. This is passage-level co-occurrence, not entity recognition.
- **E9 (adaptive selective suppression)** multiplies E8's penalty per topic by
  the fraction of its distinct tokens absent from the positive query. For
  "Apollo 13" the factor is 1/2, so a base penalty of 0.5 becomes 0.25.
  The overlap rule is a heuristic. It includes common words and numbers.

Each negative score is divided by its corpus maximum after context filtering.
Subtract the strongest weighted negative score times the maximum positive BM25
score from each positive score, flooring at zero. Missing or fully shared
topics contribute no selective penalty. A zero selection disables suppression.
When the selection differs from 0.5, E8_reference and E9_reference also report
the original E5 strength of 0.5 for comparison. Keep these separate from the
selected results.

### Frozen test replay

After generating a completed test run with the same model and topic settings,
use the corresponding development selection. Replace the two paths below.

```powershell
& $py -m src.suppression --run TEST_RUN_DIR --frozen DEV_REPLAY_DIR/selection.json
```

Test replay never searches the grid. It checks the development selection against
the model, index and suppression code. It evaluates exactly the questions in
the source run. Use a six-tier test run for all 3,500 questions.

Read `summary.csv` for overall and per-tier rates and judged counts,
`per_query_metrics.csv` for ranks and ordered document IDs, and `topics.jsonl`
for the shared and rejected words, adaptation factors and selected penalties.
`manifest.json` records provenance. Only development replay writes
`selection.json`. Check for `COMPLETE` before using the output.
