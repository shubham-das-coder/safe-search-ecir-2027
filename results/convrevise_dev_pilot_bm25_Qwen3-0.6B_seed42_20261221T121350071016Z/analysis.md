# convrevise_dev_pilot_bm25_Qwen3-0.6B_seed42_20261221T121350071016Z

50 questions. 5 generation fallbacks.

Positive paired improvements favor correction awareness. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = False (None means inapplicable).

- Follow-up vs full_history removed 1 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Follow-up vs recent_history removed 3 stale hits and introduced 0. Gold hits gained 4, lost 1.
- Follow-up vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 8, lost 0.