# Controlled correction experiments 27–29

Run from the project root with the project Python environment.

    python -m research.exp27
    python -m research.exp28
    python -m research.exp29

Requires the existing BANKING77 data, local retrievers and selector, experiment 21 frozen thresholds, and google/flan-t5-small revision 0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab in models/google/flan-t5-small. Archive all three result directories before changing inputs. Each experiment keeps its own query and top-100 ranking caches under expNN/full/banking77. Each expNN/full contains per_question.csv, summary.csv and paired.csv.

All methods use the same 308 synthetic corrections from experiment 19, four per target intent, and 10,003 indexed training utterances. Success requires a target hit and zero rejected-intent hits in the first ten. Exposure is the fraction of those ten from the rejected class. These are proxy labels. Paired differences are variant minus reference with exploratory 95% percentile intervals from 5,000 target-intent bootstrap draws, without multiplicity correction.

* 27 compares greedy FLAN rewriting with raw current query, rule-guided top-one and adaptive selection. Median milliseconds cover query preparation only. The selector and generator ran concurrently for part of this run. Times include cold starts and are shared across retrievers.
* 28 supplies known spans to selection while retaining the original correction in retrieval. Top-one uses only the intended span. Adaptive also uses rejected terms.
* 29 changes the rejection cue, moves rejection after the request with standardized wording, or appends a weather exchange. The reversed condition also changes wording, so its effect cannot be attributed solely to order. Overlap is the fraction of top-ten IDs shared with the corresponding original selector. For FLAN the reference is the raw current query.

Each runner saves directly under results/expNN/full and runs its own paired analysis. Original combined-run provenance is retained under results/legacy27_29.
