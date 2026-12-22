# convrevise_dev_run_bm25_Qwen3.8-27B_seed42_20261222T102957419428Z

431 questions. 0 generation fallbacks.

Positive paired improvements favor contrastive. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'abstained': 378, 'generated': 53}
- full_history {'abstained': 269, 'generated': 162}
- recent_history {'generated': 112, 'abstained': 319}
- correction_aware {'abstained': 271, 'generated': 160}
- contrastive {'abstained': 271, 'generated': 160}

- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 29, lost 0.
- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 1, lost 0.
- Return-1 vs recent_history removed 2 stale hits and introduced 0. Gold hits gained 19, lost 2.
- Return-1 vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs raw_query removed 0 stale hits and introduced 2. Gold hits gained 30, lost 0.
- Return-2+ vs full_history removed 1 stale hits and introduced 1. Gold hits gained 0, lost 1.
- Return-2+ vs recent_history removed 9 stale hits and introduced 0. Gold hits gained 28, lost 0.
- Return-2+ vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Correction vs raw_query removed 7 stale hits and introduced 1. Gold hits gained 32, lost 1.
- Correction vs full_history removed 1 stale hits and introduced 1. Gold hits gained 2, lost 4.
- Correction vs recent_history removed 5 stale hits and introduced 0. Gold hits gained 24, lost 2.
- Correction vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Self-repair vs raw_query removed 1 stale hits and introduced 0. Gold hits gained 17, lost 0.
- Self-repair vs full_history removed 1 stale hits and introduced 0. Gold hits gained 2, lost 1.
- Self-repair vs recent_history removed 6 stale hits and introduced 0. Gold hits gained 14, lost 0.
- Self-repair vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Follow-up vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 27, lost 0.
- Follow-up vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Follow-up vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 3, lost 1.
- Follow-up vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Value revision vs raw_query removed 0 stale hits and introduced 4. Gold hits gained 16, lost 0.
- Value revision vs full_history removed 1 stale hits and introduced 1. Gold hits gained 1, lost 2.
- Value revision vs recent_history removed 3 stale hits and introduced 3. Gold hits gained 4, lost 3.
- Value revision vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.