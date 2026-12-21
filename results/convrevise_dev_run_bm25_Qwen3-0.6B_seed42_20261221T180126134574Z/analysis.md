# convrevise_dev_run_bm25_Qwen3-0.6B_seed42_20261221T180126134574Z

50 questions. 5 generation fallbacks.

Positive paired improvements favor correction awareness. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'abstained': 26, 'generated': 24}
- full_history {'generated': 25, 'abstained': 25}
- recent_history {'abstained': 25, 'generated': 25}
- correction_aware {'generated': 25, 'abstained': 25}

- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 2.
- Return-1 vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 3, lost 2.
- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 4, lost 0.
- Return-2+ vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 1, lost 0.
- Return-2+ vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 1, lost 0.