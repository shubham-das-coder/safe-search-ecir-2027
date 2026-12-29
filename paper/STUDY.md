# When corrections fail in conversational search

## Does the problem come from the latest wording or the preceding conversation?

A user can correct a system by naming both a requested topic and a rejected one. Suppose the previous answers discuss Minneapolis and the user asks for New York while explicitly excluding Minneapolis. Deleting the word Minneapolis from this last request leaves the rest of the conversation untouched. A retriever can still find substantial support for the rejected topic in that history.

We study three interventions separately. First, we remove the explicit rejection from the current query. Second, we filter earlier turns that mention content terms from the rejection. Third, we penalize matching passages after retrieval. These operations act at different stages of the pipeline. We evaluate each on relevant evidence and evidence labelled obsolete by the benchmark.

## Relationship to existing research

[MemRevise and ConvRevise](https://arxiv.org/abs/2610.24672) introduced this benchmark and studied suppression and reactivation with revisable memory. [HAConvDR](https://aclanthology.org/2024.findings-acl.792/) investigated conversational history selection for dense retrieval. [E-SENS](https://aclanthology.org/2026.groundlm-1.28/) studied exclusion-sensitive penalization. Our contribution is an empirical decomposition of how current wording, historical mentions and candidate reranking interact on paired requests. The study uses existing data and established retrieval models. Absolute numbers from those papers are not comparable to our selected population and search configuration.

## What counts as success?

We measure reciprocal rank of the first gold result through rank ten, the share of the top ten labelled stale, and joint success. A successful list contains at least one judged relevant passage and no judged stale passage among its first ten. This last measure can distinguish two lists with identical reciprocal rank when one list contains a rejected result lower down. A list with no judged relevant passage always fails. The labels are incomplete, so absence of a stale label cannot guarantee that every returned passage is suitable.

We use 1,239 test corrections for the full-policy analysis. The paired text interventions require unambiguous clause boundaries under the frozen parser. They cover 448 questions from 421 conversations. Coverage differs by source, from 182/759 on TopiOCQA to 108/262 on CORAL and 158/218 on OR-QuAC. Source-level results matter because the selected subset overrepresents OR-QuAC. The initial parser changed after inspection of early results. We treat this study and its additional comparisons as exploratory.

## The cost of naming the rejected topic depends on history

On the 448 paired corrections, explicitly naming the rejected topic increases the share of stale passages in the absence of history by 4.80 percentage points on BM25, 0.54 on E5, 1.00 on BGE and 2.92 on Hybrid. With history, all four differences fall below 0.2 points. The change in the gap survives multiple-comparison adjustment for BM25, BGE and Hybrid. E5 is inconclusive after adjustment.

A smaller incremental effect does not mean the conversation has become safer. BM25 retrieves 16.79% labelled stale results with history even after deleting the rejection. Its exposure falls to zero on the same positive request alone. Deleting a clause and removing an earlier turn therefore test distinct explanations of failure.

![Paired history effects](figures/history.png)

*Intervals are pointwise 95% conversation-cluster bootstrap intervals. The left panel measures the rejection gap with history minus the gap without history. The middle panel uses 231 matched cases and the right panel uses 448.*

## Does filtering help simply because the input becomes shorter?

For 231 questions from 209 conversations, we can remove as many words from other turns as from the turns matching the rejected topic. This retains the rejected-topic turns in the control. The comparisons below always pair the same underlying questions. The control can remove partial turns and changes positions differently. It isolates total word budget imperfectly, which motivates additional whole-turn controls.

| System | Change in exposure, pp | Change in MRR | Change in joint success, pp | 95% interval for joint success, pp |
|---|---:|---:|---:|---:|
| BM25 | −8.35 | +0.0858 | +12.99 | +7.66 to +18.58 |
| E5 | −6.06 | +0.0846 | +16.02 | +10.55 to +21.52 |
| BGE | −7.40 | +0.1152 | +21.65 | +15.09 to +28.32 |
| Hybrid | −8.79 | +0.1033 | +18.61 | +13.33 to +24.24 |

All 12 differences have Holm-adjusted p = 0.0036 within 36 additional comparisons. The direction of each joint-success contrast is consistent across sources, although the magnitudes differ. Compared with removing history entirely while keeping the original correction, targeted removal increases joint success by 8.26 to 14.96 points. It can also increase stale exposure relative to no history. Retaining useful context and minimizing the number of stale passages are distinct objectives.

See the [additional paired tests](tables/tests.csv) and [source deltas](../history_contrasts.csv).

## How often does a failed correction recover?

Synthetic follow-ups repeat the same request without adding factual information. We evaluate the original correction and turns 1, 2, 3, 5 and 10. A recovery requires an initial failure followed by at least one observed success. Questions that succeed immediately are excluded from this denominator.

| System | Initial failures | Later successes | Conditional recovery | 95% interval | No gold ever | Gold only alongside stale |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 1,092 | 41 | 3.75% | 2.65–4.91% | 782 | 269 |
| E5 | 1,058 | 64 | 6.05% | 4.66–7.50% | 755 | 239 |
| BGE | 1,020 | 76 | 7.45% | 5.90–9.07% | 801 | 143 |
| Hybrid | 1,081 | 81 | 7.49% | 5.93–9.07% | 684 | 316 |

For each row, later successes and the final two columns partition the initial failures. The dominant failure is lack of gold in the top ten at every sampled checkpoint. A stale-only evaluation would miss that distinction. Follow-ups are scripted, observed at unequal intervals and use the original judgments. The curves describe these probes rather than user patience or natural recovery time.

![Outcomes and conditional recovery](figures/recovery.png)

## Negative results and boundary conditions

* Inserting reminders produced no reliable linear exposure slope. BM25 MRR declined by 0.0042 per added reminder, with adjusted p = 0.0012. This separates the effect on relevant ranking from the effect on stale exposure.
* Across seven wording variants, joint success changes on 6 BM25, 25 E5, 24 BGE and 18 Hybrid questions out of 448. Consistent failure also counts as consistency. These results do not establish wording equivalence.
* Repeating rejected content five times gives lower MRR than the matched repetition control on BM25 and Hybrid. These are scripted attempts. They do not establish which strategy users would choose.
* Experiment 16's selective method lost prior gold hits on 15/442 BM25, 3/399 E5, 7/348 BGE and 11/471 Hybrid queries, even though net hit counts improved. Action accuracy remains unknown because the test set lacks action labels.
* A development constraint on relevance retention does not guarantee equivalent test retention. The hybrid pool-rescoring effect is especially large, so the test sensitivity curves use a common candidate pool. They are diagnostic and do not select a weight.

![Exposure and relevance across penalty weights](figures/penalty.png)

*Each curve uses 448 parsed cases, with weights 0 to 1 in increments of 0.1. Higher and farther left is preferable. These are sampled trade-off curves, not an optimized frontier.*

## Does a learned selector improve on the proposed intervention?

On 448 parsed corrections, a frozen MiniLM cross-encoder scoring prior turns against the intended request delivered higher joint success than the combined filter and penalty on every retriever. With BGE, joint success was 56.5% for the selector, 50.9% for the combined intervention and 16.7% for full history. T5-CANARD achieved 43.8% joint success but a higher MRR than the selector on BGE (0.312 versus 0.303). Across all 1,239 corrections, using original retrieval for unparsed inputs reduced the BGE selector's joint success to 32.0%. These comparisons point to turn selection and parser coverage as priorities.

The selector's advantage over standalone intent did not replicate in the 73-case secondary check. Its exposure ranged from 12.9% to 16.4% there, compared with 1.4% to 1.9% on the parsed test set. Differences in source mix and construction limit the comparison. We cannot conclude that the learned selector consistently minimizes exposure or that the combined penalty is superior. The strongest evidence concerns which input interventions change retrieval on a fixed set of corrections.

## Scope of the conclusions

The benchmark contains constructed and spliced corrections. Lexical overlap may identify benchmark structure, and deleting a whole turn can discard useful facts. Six provisionally aligned follow-ups, zero verified natural restoration cases and seven synthetic restoration seeds do not support conclusions about reversible memory. No generated-answer correctness was evaluated. The strongest next validation is an independently collected, human-judged set with naturally occurring corrections and a frozen test protocol.

[Experiment 17 comparisons](RESULTS.md) · [Methods, reproduction and review guide](PROTOCOL.md)
