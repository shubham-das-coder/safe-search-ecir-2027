# convrevise_dev_run_bm25_Ministral-3-14B-Instruct-2512_seed42_20261222T174743987067Z

431 questions. 4 generation fallbacks.

Positive paired improvements favor contrastive. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'abstained': 299, 'generated': 132}
- full_history {'generated': 272, 'abstained': 157, 'truncated': 2}
- recent_history {'generated': 199, 'abstained': 231, 'truncated': 1}
- correction_aware {'generated': 281, 'abstained': 148, 'truncated': 2}
- contrastive {'generated': 279, 'abstained': 150, 'truncated': 2}

- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 31, lost 2.
- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 8.
- Return-1 vs recent_history removed 11 stale hits and introduced 0. Gold hits gained 27, lost 3.
- Return-1 vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs raw_query removed 0 stale hits and introduced 1. Gold hits gained 29, lost 1.
- Return-2+ vs full_history removed 1 stale hits and introduced 1. Gold hits gained 3, lost 6.
- Return-2+ vs recent_history removed 19 stale hits and introduced 0. Gold hits gained 25, lost 0.
- Return-2+ vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Correction vs raw_query removed 7 stale hits and introduced 1. Gold hits gained 25, lost 2.
- Correction vs full_history removed 1 stale hits and introduced 0. Gold hits gained 4, lost 9.
- Correction vs recent_history removed 7 stale hits and introduced 1. Gold hits gained 17, lost 2.
- Correction vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Self-repair vs raw_query removed 1 stale hits and introduced 3. Gold hits gained 11, lost 0.
- Self-repair vs full_history removed 2 stale hits and introduced 0. Gold hits gained 1, lost 8.
- Self-repair vs recent_history removed 13 stale hits and introduced 2. Gold hits gained 8, lost 2.
- Self-repair vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Follow-up vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 26, lost 0.
- Follow-up vs full_history removed 0 stale hits and introduced 0. Gold hits gained 4, lost 3.
- Follow-up vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 9, lost 4.
- Follow-up vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Value revision vs raw_query removed 0 stale hits and introduced 7. Gold hits gained 13, lost 1.
- Value revision vs full_history removed 2 stale hits and introduced 2. Gold hits gained 4, lost 4.
- Value revision vs recent_history removed 6 stale hits and introduced 3. Gold hits gained 4, lost 5.
- Value revision vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.