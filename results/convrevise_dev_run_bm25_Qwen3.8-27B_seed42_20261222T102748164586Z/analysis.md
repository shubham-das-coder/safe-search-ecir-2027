# convrevise_dev_run_bm25_Qwen3.8-27B_seed42_20261222T102748164586Z

5 questions. 0 generation fallbacks.

Positive paired improvements favor contrastive. Intervals use 2,000 paired conversation bootstrap samples. MRR uses reciprocal ranks. Other differences use percentage points. Missing judgments are excluded per metric. Return misses are candidates for manual review, since retrieval alone cannot establish intent recognition.

Pilot screen passed = None (None means inapplicable).

## Answer generation outcomes (not accuracy)
- raw_query {'abstained': 4, 'generated': 1}
- full_history {'abstained': 4, 'generated': 1}
- recent_history {'abstained': 4, 'generated': 1}
- correction_aware {'abstained': 4, 'generated': 1}
- contrastive {'abstained': 4, 'generated': 1}

- Correction vs raw_query removed 0 stale hits and introduced 0. Gold hits gained 1, lost 0.
- Correction vs full_history removed 0 stale hits and introduced 0. Gold hits gained 0, lost 1.
- Correction vs recent_history removed 0 stale hits and introduced 0. Gold hits gained 1, lost 0.
- Correction vs correction_aware removed 0 stale hits and introduced 0. Gold hits gained 0, lost 0.