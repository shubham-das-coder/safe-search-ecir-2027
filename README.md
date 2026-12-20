# Topic transitions in conversational retrieval and RAG

The main question is whether changing topics alters the benefit of including prior questions, and whether a filter improves both passage ranking and the final answer. Compare the same follow-up across policies. Use train conversations for development and reserve validation and test for evaluation.

## Start here

Open [the experiment dashboard](results/index.html) for charts and tables or
[the comparison CSV](results/comparison.csv) for one row per run. Both files
are generated locally. [Dataset preparation](datasets/datasets.txt) documents
the exact field mapping. Preview and Evaluate run the four original policies.
StudyPreview and Study add the complete analysis.

```powershell
# Quick check on both datasets using the existing preview collections
.\run.ps1 -Stage StudyPreview -Limit 10 -RetrievalOnly

# Include offline integration tests with cached models and small real samples
$env:CHECK_MODELS='1'
.\run.ps1 -Stage Test
Remove-Item Env:CHECK_MODELS

# Evaluate the topic detector on TopiOCQA training conversations
.\.venv\Scripts\python.exe calibrate.py

# After building both full passage collections
.\run.ps1 -Stage Study -Model all -RetrievalOnly
.\run.ps1 -Stage Study -Model rrf
```

Study defaults to both datasets and BM25 with Qwen generation. Use
`-Dataset topiocqa` or `-Dataset qrecc` for one dataset. Use `-Model all` without
`-RetrievalOnly` for generation with every retriever. A question limit does
not limit indexing. Dense vectors alone take about 1,536 bytes per passage
for E5-small and 3,072 for E5-base, plus IDs, caches and other indexes.
Check available storage first. Full CPU runs can be very slow. Run sequentially.

The default threshold is **0.80**. A cosine similarity below 0.80 indicates a
topic change. A score of 0.80 or higher indicates the same topic. Use
`-Threshold 0.78` to reproduce the earlier setting. See [full calibration](TOPIC_CALIBRATION.md)
for the balance constraint and validation results. The separate change-F1 sweep writes
results/calibration_train.csv with the highest training change F1 marked.
Use the same preselected threshold across runs. The optional calibrate.py
argument `--conversations 10` is for testing only. Avoid choosing thresholds
on the evaluation split. Sensitivity sweeps hold the topic groups fixed.

## Reading the results

Each report section links to a CSV. All comparisons pair the same questions.
Generation metrics require reference answers. Empty groups are omitted.

| File | Comparison |
| --- | --- |
| overview.csv | All, recent and adaptive against question alone, overall and by topic |
| length.csv and turn.csv | Observed history length and original turn number separately |
| length_by_topic.csv | All minus question within each history and topic group |
| windows.csv | Last 1, 2, 3 (recent), 5, 10 and all vs question on identical turns with at least 10 earlier questions |
| prior_changes.csv | Earlier changes before the current transition, grouped as 0, 1, 2 or 3+ |
| mitigation.csv | Recent and adaptive against all history |
| thresholds.csv | Adaptive cutoffs 0.70, 0.74, 0.78, 0.80, 0.82 and 0.86 against all history |
| detector.csv | Topic detector precision, recall and F1 for annotated TopiOCQA turns |
| contrasts.csv | Direct comparisons with conversation bootstrap intervals |
| questions.csv | Per-question MRR@10 for tracing gains and losses using qid |

The runner computes 14 conditions. At the default threshold one sweep condition
duplicates adaptive. Identical queries and evidence can reuse computation.
E5 may truncate older history at 512 tokens. The generator sees the same recent
questions across conditions.

First check whether the all-history effect on changed topics is negative.
Then compare that effect with same-topic turns. A negative interaction means
the change-minus-same difference is more negative at 7+ earlier questions than
at 1–3. The 4–6 range remains in descriptive tables. A relative difference
alone does not establish absolute harm. History length and question difficulty
can be related. The matched window analysis varies history on fixed questions.

Direct contrasts resample whole conversations jointly across cells using
10,000 draws and seed 42. Blank estimates indicate missing cells. Intervals
require two or more conversations per cell and at least 95% valid draws.
These are exploratory, unadjusted 95% intervals. Preselect primary contrasts.
QReCC predictions compare adjacent observed questions even across numbering
gaps. Validate them independently before drawing conclusions. E5-small also
guides filtering. E5-base and RRF share a dense component.

## Data

Every dataset file is UTF-8 JSONL. Each line is one record. Keep the two sources and their original splits separate.

| File | Turns | Conversations | Turns with passage IDs | Labeled topic changes |
| --- | ---: | ---: | ---: | ---: |
| [TopiOCQA train](datasets/topiocqa/train.jsonl) | 45,450 | 3,509 | 45,450 | 11,116 |
| [TopiOCQA validation](datasets/topiocqa/validation.jsonl) | 2,514 | 205 | 2,514 | 612 |
| [QReCC train](datasets/qrecc/train.jsonl) | 63,501 | 10,823 | 0 | Unknown |
| [QReCC test](datasets/qrecc/test.jsonl) | 16,451 | 2,775 | 8,282 | Unknown |

All 127,916 turns have the same 22 keys in the same order.

- Identity uses `dataset`, `split`, `qid`, `conversation_id` and `turn_id`. Use qid as the unique key. Conversation numbers repeat across splits.
- Inputs include `question`, `history` (prior original questions, oldest first), `history_size` and `context` (unmodified source list, which may include rewrites or answers). QReCC has gaps in turn numbering. History uses only observed earlier turns.
- References include `answer`, `additional_answers`, `rewrite`, `answer_url`, `rationale`, `relevant_ids` and `scorable`. Missing passage IDs give an empty list and scorable=false. Keep these rows for other tasks.
- Metadata includes `topic`, `previous_topic`, `topic_change`, `topic_section`, `is_nq` and `conversation_source`. Missing scalar labels are null. A change requires two consecutive known, different source topics. A new topic can still depend on the previous turn.

Passages have three keys, `doc_id`, `title` and `text`. Join a turn's relevant_ids to doc_id within its dataset. The two full collections are written atomically to `datasets/<dataset>/passages.jsonl` only after all referenced IDs are found. The code keeps raw downloads, model weights and derived search indexes outside datasets in the ignored .cache directory.

## Run on Windows

Use PowerShell in the project root with Python 3.12. The existing .venv contains the dependencies. The Test stage validates every history across all four turn files and runs the unit tests.

```powershell
.\run.ps1 -Stage Test
.\run.ps1 -Stage Preview
.\run.ps1 -Stage Evaluate -Dataset topiocqa -Model bm25 -Limit 20
.\run.ps1 -Stage Evaluate -Dataset qrecc -Model bm25 -RetrievalOnly
```

Preview uses one fixed follow-up per dataset and two retrieved passages per prompt. TopiOCQA passages_preview.jsonl includes 31,214 distinct passages embedded in the two splits, with curly apostrophes normalized. QReCC passages_preview.jsonl contains the first 5,000 complete lines from the first Wayback ZIP member. It is an unverified prefix until the archive checksum passes. Preview requires all judged IDs in the small collection. Its scores are only for checking the software.

Evaluate requires the full passage file. It defaults to all judged follow-ups, three retrieved passages and a local generator. Run one dataset at a time. Full indexes may require substantial extra disk space. BM25 is the most practical starting point on this CPU. Dense models scan every passage for each batch.

- Retrieval options are bm25, e5small, e5base and rrf (BM25 plus E5-base, fusion constant 60). E5-small also estimates similarity. Dense inputs truncate at 512 tokens.
- The four searches use the current question alone, all earlier questions, the last three, or an adaptive suffix. Adaptive selection discards turns through the last adjacent similarity below 0.80 and keeps the immediate antecedent for certain pronouns. The pronoun heuristic still needs validation. The current question is first, followed by earlier questions newest first.
- The local Qwen2.5-0.5B-Instruct model sees the same current question and last three prior questions across policies. Only the evidence changes. Each snippet is limited to 192 tokens and generation to 48 new tokens. The question-only policy describes retrieval. To isolate answer generation from history, change the generator input in a separate run.
- Source answers, original mixed context, annotated topics, rewrites, passage judgments and future turns never enter search strings or generation prompts. Check supporting text manually before attributing an answer to a passage.

## Results

Each run prints a JSONL path under results. Identical runs resume by question and mode. Avoid concurrent writes to the same run or index. The records include the actual query, change estimate, retrieved IDs and scores, evidence IDs, generated text, model revisions and evaluation metrics. To summarize a run, pass the printed path to report.py.

```powershell
.\.venv\Scripts\python.exe report.py <run-file.jsonl> --baseline question
.\.venv\Scripts\python.exe report.py <run-file.jsonl> --baseline all
```

Use the first comparison for the effect of history and the second for mitigation. Positive change means improvement. Check MRR@10, nDCG@10, Recall@100, normalized exact match and token F1 separately. The last two measure wording overlap, not factual support. Summary intervals use 10,000 conversation bootstrap draws, without multiplicity correction. One conversation has no interval. QReCC groups are model predictions, not human labels. Validate a sample independently before drawing cross-dataset conclusions.

## Rebuild only when needed

```powershell
.\run.ps1 -Stage Setup
.\run.ps1 -Stage Data
.\run.ps1 -Stage Corpora
```

Setup downloads the models. Data restores the four query splits and embedded passages. Corpora resumes missing archives and converts them. Do not start a second transfer while the first is running. The two archives total about 40.3 GB before extraction. Temporary .part files are incomplete. Check .cache/sources.log and .cache/conversion.log for the initial background job. If interrupted, rerun Corpora after the job exits. To regenerate the QReCC preview from a downloaded archive, use `.venv\Scripts\python.exe prepare.py preview`.

Sources include [TopiOCQA](https://huggingface.co/datasets/McGill-NLP/TopiOCQA), its [Wikipedia collection](https://zenodo.org/records/6149599), and the [QReCC release](https://zenodo.org/records/5760304). Respect source licenses before sharing. The earlier exploratory pipeline and pilot outputs remain in Git history at f8fba99.
