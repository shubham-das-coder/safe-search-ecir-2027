# empty

431 questions. 6 generation fallbacks.

Positive paired improvements favor contrastive. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'abstained': 318, 'generated': 113}
- full_history {'abstained': 292, 'generated': 137, 'truncated': 2}
- recent_history {'abstained': 292, 'generated': 137, 'truncated': 2}
- correction_aware {'abstained': 286, 'generated': 143, 'truncated': 2}
- contrastive {'abstained': 286, 'generated': 143, 'truncated': 2}

- Return-1 vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 5, lost 3.
- Return-1 vs full_history removed 0 stale hits and introduced 0. Gold hits gained 1, lost 3.
- Return-1 vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 1, lost 3.
- Return-1 vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Return-2+ vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 3, lost 1.
- Return-2+ vs full_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 2.
- Return-2+ vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 2.
- Return-2+ vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Correction vs raw_query removed 5 stale hits and introduced 1. Gold hits gained 7, lost 3.
- Correction vs full_history removed 0 stale hits and introduced 2. Gold hits gained 3, lost 1.
- Correction vs recent_history removed 0 stale hits and introduced 2. Gold hits gained 3, lost 1.
- Correction vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Self-repair vs raw_query removed 1 stale hits and introduced 2. Gold hits gained 1, lost 0.
- Self-repair vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Self-repair vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Self-repair vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Follow-up vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 4, lost 2.
- Follow-up vs full_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 1.
- Follow-up vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 1.
- Follow-up vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.
- Value revision vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 3, lost 1.
- Value revision vs full_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 0.
- Value revision vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 2, lost 0.
- Value revision vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.