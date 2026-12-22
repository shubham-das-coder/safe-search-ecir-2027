# drop_both

431 questions. 0 generation fallbacks.

Positive paired improvements favor contrastive. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'abstained': 375, 'generated': 56}
- full_history {'abstained': 278, 'generated': 153}
- recent_history {'abstained': 300, 'generated': 131}
- correction_aware {'abstained': 277, 'generated': 154}
- contrastive {'abstained': 296, 'generated': 135}

- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 30, lost 0.
- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 5.
- Return-1 vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 6, lost 7.
- Return-1 vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 1, lost 5.
- Return-2+ vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 22, lost 0.
- Return-2+ vs full_history removed 2 stale hits and introduced 0. Gold hits gained 0, lost 10.
- Return-2+ vs recent_history removed 3 stale hits and introduced 0. Gold hits gained 9, lost 9.
- Return-2+ vs correction_aware removed 1 stale hits and introduced 0. Gold hits gained 0, lost 10.
- Correction vs raw_query removed 7 stale hits and introduced 0. Gold hits gained 24, lost 1.
- Correction vs full_history removed 1 stale hits and introduced 0. Gold hits gained 4, lost 4.
- Correction vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 10, lost 4.
- Correction vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 2, lost 1.
- Self-repair vs raw_query removed 1 stale hits and introduced 0. Gold hits gained 10, lost 0.
- Self-repair vs full_history removed 0 stale hits and introduced 0. Gold hits gained 4, lost 3.
- Self-repair vs recent_history removed 4 stale hits and introduced 0. Gold hits gained 8, lost 2.
- Self-repair vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 1, lost 1.
- Follow-up vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 24, lost 0.
- Follow-up vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 3.
- Follow-up vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 1.
- Follow-up vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Value revision vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 2, lost 1.
- Value revision vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Value revision vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 2.
- Value revision vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.