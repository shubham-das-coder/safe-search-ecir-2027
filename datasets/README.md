# Dataset inventory

The examples folder contains one TopiOCQA validation record transcribed from the local source, one synthetic QReCC schema example and a toy passage. They are excluded from experiments. The raw, sample and full directories are destinations for preparation.

The official [TopiOCQA release](https://huggingface.co/datasets/McGill-NLP/TopiOCQA) provides JSONL with Gold_passage.id and Topic. [The authors' download manifest](https://github.com/McGill-NLP/topiocqa/blob/main/download_data.py) identifies the segmented Wikipedia TSV. Numeric TSV IDs get the wiki namespace when present in the judgments. Raw files stay intact.

The [QReCC archive](https://zenodo.org/records/5760304) provides JSON conversation arrays and web passage shards. Use Passages for the configured QReCC release and Answer_passages for exports using that field. Answer_URL and Rewrite never substitute for judgments. See the [authors' documentation](https://github.com/apple/ml-qrecc). Check the source licenses before redistribution.

Each version and dataset has queries.jsonl, labels.jsonl, conditions.jsonl, passages.jsonl and corpus.json after preparation. Full also includes train.jsonl for separate analysis. The retrieval populations are validation for TopiOCQA and test for QReCC. Full means all evaluation turns and all passages. Training turns are never pooled into evaluation.

Each query has dataset, split, qid, conversation_id, turn_id, history, history_size, question, answer, rewrite, question_words, topic, topic_change, requirement_change, gender_change, relevant_ids and scorable. A history element contains question and answer. Missing annotations are null. Missing judgments produce an empty list and scorable=false. The labels sidecar stores automatic inferences. Each passage contains a string doc_id, title and text.

Sampling uses a seed-keyed hash of the query ID. Each eligible condition gets up to 100 rows. The union can exceed 100. Where a cohort spans lengths or gender variants, sorting is shared. Reduced corpus preparation reads the complete official corpus once, retains all selected judgments and reservoir-samples 10,000 other passages. An absent judged ID stops preparation. All modes keep raw checksums. Do not substitute the example files for raw data.
The local validation file was copied from E:\topiocqa_valid.jsonl to datasets/raw/topiocqa. Its provenance and checksum against the upstream release remain unverified. Preparation reuses the local file and records its digest. No QReCC source file was available in the project.
