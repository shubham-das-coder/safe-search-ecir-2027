# convrevise_dev_dev200_bm25_Qwen3-0.6B_seed42_20261221T152317607581Z

200 questions. 17 generation fallbacks.

Positive paired improvements favor correction awareness. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

- Follow-up vs full_history removed 1 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Follow-up vs recent_history removed 4 stale hits and introduced 1. Gold hits gained 7, lost 2.
- Follow-up vs raw_query removed 0 stale hits and introduced 1. Gold hits gained 11, lost 1.
- Correction vs full_history removed 2 stale hits and introduced 2. Gold hits gained 5, lost 4.
- Correction vs recent_history removed 5 stale hits and introduced 3. Gold hits gained 12, lost 5.
- Correction vs raw_query removed 5 stale hits and introduced 1. Gold hits gained 12, lost 4.
- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-1 vs recent_history removed 6 stale hits and introduced 0. Gold hits gained 2, lost 0.
- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Return-2+ vs recent_history removed 4 stale hits and introduced 0. Gold hits gained 4, lost 0.
- Return-2+ vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 3, lost 0.