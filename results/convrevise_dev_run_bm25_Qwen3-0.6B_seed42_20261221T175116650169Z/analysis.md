# convrevise_dev_run_bm25_Qwen3-0.6B_seed42_20261221T175116650169Z

2 questions. 0 generation fallbacks.

Positive paired improvements favor correction awareness. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'generated': 1, 'abstained': 1}
- full_history {'generated': 1, 'abstained': 1}
- recent_history {'generated': 1, 'abstained': 1}
- correction_aware {'generated': 1, 'abstained': 1}

- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-1 vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.