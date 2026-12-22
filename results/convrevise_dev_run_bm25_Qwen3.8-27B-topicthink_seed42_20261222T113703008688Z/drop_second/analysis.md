# drop_second

431 questions. 0 generation fallbacks.

Positive paired improvements favor contrastive. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'abstained': 376, 'generated': 55}
- full_history {'abstained': 266, 'generated': 165}
- recent_history {'abstained': 311, 'generated': 120}
- correction_aware {'abstained': 268, 'generated': 163}
- contrastive {'abstained': 275, 'generated': 156}

- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 28, lost 0.
- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 4, lost 9.
- Return-1 vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 15, lost 8.
- Return-1 vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 1, lost 6.
- Return-2+ vs raw_query removed 0 stale hits and introduced 2. Gold hits gained 23, lost 0.
- Return-2+ vs full_history removed 2 stale hits and introduced 1. Gold hits gained 0, lost 12.
- Return-2+ vs recent_history removed 10 stale hits and introduced 1. Gold hits gained 21, lost 2.
- Return-2+ vs correction_aware removed 1 stale hits and introduced 0. Gold hits gained 1, lost 9.
- Correction vs raw_query removed 7 stale hits and introduced 0. Gold hits gained 29, lost 0.
- Correction vs full_history removed 1 stale hits and introduced 0. Gold hits gained 1, lost 5.
- Correction vs recent_history removed 5 stale hits and introduced 0. Gold hits gained 18, lost 3.
- Correction vs correction_aware removed 1 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Self-repair vs raw_query removed 1 stale hits and introduced 0. Gold hits gained 14, lost 0.
- Self-repair vs full_history removed 1 stale hits and introduced 0. Gold hits gained 2, lost 3.
- Self-repair vs recent_history removed 6 stale hits and introduced 0. Gold hits gained 12, lost 1.
- Self-repair vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Follow-up vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 25, lost 0.
- Follow-up vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 3.
- Follow-up vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 3, lost 4.
- Follow-up vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Value revision vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 12, lost 0.
- Value revision vs full_history removed 4 stale hits and introduced 0. Gold hits gained 2, lost 6.
- Value revision vs recent_history removed 4 stale hits and introduced 0. Gold hits gained 5, lost 6.
- Value revision vs correction_aware removed 4 stale hits and introduced 0. Gold hits gained 1, lost 5.