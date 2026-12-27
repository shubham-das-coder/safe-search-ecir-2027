# Experiment results

The full runs for experiments 01–09 and 11–16 finished on 28 December 2026. Experiment 10 was skipped. Earlier progress notes in the project describe intermediate states.

Use [the original report](full/report.md) for 01–08 and each experiment's `full/summary.csv` for the complete eligible set. The `sample` directories contain smaller checks. Experiments 09 and 15 also have `recovery.csv` and per-question trajectories.

- [09](exp09/full/summary.csv) tested 1,239 corrections at six checkpoints with synthetic follow-ups.
- [11](exp11/full/summary.csv) tested 16 synthetic variations of seven underlying corrections. Five came from TopiOCQA and two from OR-QuAC. No CORAL examples met the criteria. These are exploratory examples with title-based relevance proxies.
- [12](exp12/full/summary.csv), [13](exp13/full/summary.csv), [14](exp14/full/summary.csv) and [15](exp15/full/summary.csv) used 448 parseable corrections. The length-matched control in 12 covered 231. Experiment 14 used E5 similarity groups.
- [16](exp16/full/summary.csv) compared 18 variants on 1,239 corrections per retriever. Its cross-encoder was [MS MARCO MiniLM L6 v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a).

The repository includes derived results and figures. Raw conversations, rankings, indexes, model files and completion markers stay local. A fresh checkout needs the data and indexes to run retrieval. Regenerate reports only after producing the corresponding local rankings.
