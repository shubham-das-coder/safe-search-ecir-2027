# Conversational retrieval on TopiOCQA

The strongest reason to reconsider how much history to include was a change of topic. All four methods ranked the judged passage lower on average after adding all previous questions in 25 annotated topic-change turns. Across a separate general sample of 25 turns, the evidence was inconclusive.

## How to read the results

MRR@10 awards 1 for the correct passage at rank one, 0.5 at rank two, and zero outside the top ten. Higher is better. Each row compares the same questions with and without history. The two groups of 25 may overlap.

| Method | Question alone | With history | Topic change alone | Topic change with history |
| --- | ---: | ---: | ---: | ---: |
| E5-small | 0.423 | 0.365 | 0.342 | 0.148 |
| BM25 | 0.229 | 0.183 | 0.147 | 0.040 |
| E5-base | 0.424 | 0.456 | 0.350 | 0.158 |
| BM25 and E5-base rank fusion | 0.341 | 0.274 | 0.288 | 0.071 |

## What E5-small did

1. **History type.** History improved 10 scores, reduced 12 and left 3 unchanged. The average loss of 0.057 had a 95% interval from -0.161 to 0.273. Recall@100 stayed at 92%. For a question about cast members, context naming Dunkirk moved the passage from outside the first 100 to first. For a football question about clubs, the passage fell from first to 73rd. The annotated topic-change group had a larger average loss of 0.194, with an interval from 0.066 to 0.333.
2. **History length.** On 25 turns with at least ten prior questions, the score was 0.287 without history, 0.369 with three questions and 0.130 with ten. Ten questions reduced the score by 0.156, with an interval from 0.034 to 0.286. Three turns is a candidate to test further.
3. **Gender wording.** Male, female and neutral reader prompts scored 0.368, 0.371 and 0.365. All three pairwise intervals included zero. This test only covers these specific prompts.
4. **Question length.** Adding the penguin distractor changed the score from 0.375 to 0.447 for short dependent questions and from 0.323 to 0.295 for long dependent questions. The intervals included zero. These groups contain different questions.
5. **Filtering.** Weighting recent and similar questions scored 0.425 versus 0.362 for noisy history. The interval for the improvement spanned -0.104 to 0.218. The pilot cannot establish a reliable gain.

## Scope and checks

The local CPU run used 1,940 distinct validation passages from 2,514 TopiOCQA turns. The pilot selected 265 distinct questions, with up to 25 per condition, seed 42. The 7,176 pair records include repeated questions and methods. The 95% intervals use 10,000 conversation bootstrap draws without adjustment for multiple comparisons. Labels inferred from wording or similarity have no manual validation. The local TopiOCQA file has not been checked against the upstream release.

The standard sample's 10,000 external distractors and full Wikipedia collection were excluded. QReCC analysis found judgments on 8,282 of 16,451 turns. QReCC passage retrieval was not run. Recheck topic changes and shorter history windows on larger collections before changing retrieval defaults.

Nine tests passed. Recomputing all three metrics from saved rankings reproduced the paired differences. The Windows NumPy search matched all 5,000 ranked positions from a separate FAISS search on the E5-small general history comparison.

[Comparison tables](../combined/tables/) | [Charts](../combined/plots/) | [Detailed report](report.md) | [QReCC analysis](../sample/qrecc/analysis/statistics.json)
