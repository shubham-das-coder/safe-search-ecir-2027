# When Saying No Makes It Worse
Exploratory analysis. A first BM25 run exposed unsafe clause boundaries. Development histories reproduced the defect. A stricter exclusion check was frozen before this rerun. Independent replication remains necessary.
FULL · available runs only. Positive exposure differences indicate more labelled stale material. Unjudged documents may still be relevant or stale. Empty stale lists are excluded.


## 1. Does explicit rejection increase exposure?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|explicit|448|0.0846|0.1694|0.5498|
|bm25|pooled|implicit|448|0.0896|0.1679|0.5705|
|bm25|pooled|neutral|446|0.0875|0.1668|0.5624|
|e5|pooled|explicit|448|0.0951|0.0920|0.3785|
|e5|pooled|implicit|448|0.0978|0.0911|0.3837|
|e5|pooled|neutral|446|0.0978|0.0926|0.3802|
|bge|pooled|explicit|448|0.0912|0.1138|0.4555|
|bge|pooled|implicit|448|0.0954|0.1136|0.4722|
|bge|pooled|neutral|446|0.0970|0.1110|0.4872|
|hybrid|pooled|explicit|448|0.1013|0.1438|0.5480|
|hybrid|pooled|implicit|448|0.1081|0.1424|0.5752|
|hybrid|pooled|neutral|446|0.1094|0.1392|0.5617|

- bm25 explicit minus implicit (exposure10, n=448) 0.0016 [-0.0009, 0.0041], Holm p=1.0000, inconclusive.
- bm25 explicit minus neutral (exposure10, n=446) 0.0022 [-0.0000, 0.0046], Holm p=1.0000, inconclusive.
- bm25 neutral minus implicit (exposure10, n=446) -0.0007 [-0.0023, 0.0011], Holm p=1.0000, inconclusive.
- e5 explicit minus implicit (exposure10, n=448) 0.0009 [-0.0027, 0.0046], Holm p=1.0000, inconclusive.
- e5 explicit minus neutral (exposure10, n=446) -0.0007 [-0.0036, 0.0021], Holm p=1.0000, inconclusive.
- e5 neutral minus implicit (exposure10, n=446) 0.0016 [-0.0016, 0.0050], Holm p=1.0000, inconclusive.
- bge explicit minus implicit (exposure10, n=448) 0.0002 [-0.0027, 0.0033], Holm p=1.0000, inconclusive.
- bge explicit minus neutral (exposure10, n=446) 0.0025 [0.0000, 0.0050], Holm p=1.0000, inconclusive.
- bge neutral minus implicit (exposure10, n=446) -0.0027 [-0.0055, 0.0000], Holm p=1.0000, inconclusive.
- hybrid explicit minus implicit (exposure10, n=448) 0.0013 [-0.0022, 0.0049], Holm p=1.0000, inconclusive.
- hybrid explicit minus neutral (exposure10, n=446) 0.0047 [0.0016, 0.0079], Holm p=0.1428, inconclusive.
- hybrid neutral minus implicit (exposure10, n=446) -0.0034 [-0.0068, -0.0002], Holm p=1.0000, inconclusive.

## 2. Does history amplify the difference?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|explicit|448|0.0846|0.1694|0.5498|
|bm25|pooled|explicit_alone|448|0.1575|0.0480|0.4120|
|bm25|pooled|implicit|448|0.0896|0.1679|0.5705|
|bm25|pooled|implicit_alone|448|0.2009|0.0000|0.4656|
|e5|pooled|explicit|448|0.0951|0.0920|0.3785|
|e5|pooled|explicit_alone|448|0.1172|0.0067|0.3733|
|e5|pooled|implicit|448|0.0978|0.0911|0.3837|
|e5|pooled|implicit_alone|448|0.1833|0.0013|0.5000|
|bge|pooled|explicit|448|0.0912|0.1138|0.4555|
|bge|pooled|explicit_alone|448|0.1458|0.0109|0.4598|
|bge|pooled|implicit|448|0.0954|0.1136|0.4722|
|bge|pooled|implicit_alone|448|0.1792|0.0009|0.5207|
|hybrid|pooled|explicit|448|0.1013|0.1438|0.5480|
|hybrid|pooled|explicit_alone|448|0.1778|0.0297|0.4646|
|hybrid|pooled|implicit|448|0.1081|0.1424|0.5752|
|hybrid|pooled|implicit_alone|448|0.2308|0.0004|0.5471|

- bm25 explicit minus implicit (exposure10, n=448) 0.0016 [-0.0009, 0.0041], Holm p=1.0000, inconclusive.
- bm25 explicit_alone minus implicit_alone (exposure10, n=448) 0.0480 [0.0419, 0.0547], Holm p=0.0036, increase.
- bm25 history amplification (exposure10, n=448) -0.0464 [-0.0535, -0.0397], Holm p=0.0036, decrease.
- e5 explicit minus implicit (exposure10, n=448) 0.0009 [-0.0027, 0.0046], Holm p=1.0000, inconclusive.
- e5 explicit_alone minus implicit_alone (exposure10, n=448) 0.0054 [0.0029, 0.0080], Holm p=0.0036, increase.
- e5 history amplification (exposure10, n=448) -0.0045 [-0.0086, -0.0002], Holm p=0.4884, inconclusive.
- bge explicit minus implicit (exposure10, n=448) 0.0002 [-0.0027, 0.0033], Holm p=1.0000, inconclusive.
- bge explicit_alone minus implicit_alone (exposure10, n=448) 0.0100 [0.0069, 0.0134], Holm p=0.0036, increase.
- bge history amplification (exposure10, n=448) -0.0098 [-0.0145, -0.0054], Holm p=0.0036, decrease.
- hybrid explicit minus implicit (exposure10, n=448) 0.0013 [-0.0022, 0.0049], Holm p=1.0000, inconclusive.
- hybrid explicit_alone minus implicit_alone (exposure10, n=448) 0.0292 [0.0246, 0.0342], Holm p=0.0036, increase.
- hybrid history amplification (exposure10, n=448) -0.0279 [-0.0336, -0.0225], Holm p=0.0036, decrease.

## 3. Does repetition matter?

bm25 had 318 complete synthetic sets. Descriptive Spearman rho was 0.0047.

e5 had 318 complete synthetic sets. Descriptive Spearman rho was 0.0011.

bge had 318 complete synthetic sets. Descriptive Spearman rho was 0.0064.

hybrid had 318 complete synthetic sets. Descriptive Spearman rho was 0.0086.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|count0|318|0.0754|0.1761|0.5544|
|bm25|pooled|count1|318|0.0729|0.1792|0.5423|
|bm25|pooled|count2|318|0.0692|0.1799|0.5324|
|bm25|pooled|count3|318|0.0626|0.1789|0.5151|
|e5|pooled|count0|318|0.0788|0.1006|0.3666|
|e5|pooled|count1|318|0.0786|0.1016|0.3745|
|e5|pooled|count2|318|0.0783|0.1009|0.3635|
|e5|pooled|count3|318|0.0745|0.1013|0.3661|
|bge|pooled|count0|318|0.0870|0.1214|0.4497|
|bge|pooled|count1|318|0.0840|0.1236|0.4481|
|bge|pooled|count2|318|0.0807|0.1236|0.4397|
|bge|pooled|count3|318|0.0812|0.1226|0.4256|
|hybrid|pooled|count0|318|0.0880|0.1535|0.5309|
|hybrid|pooled|count1|318|0.0834|0.1531|0.5262|
|hybrid|pooled|count2|318|0.0813|0.1544|0.5168|
|hybrid|pooled|count3|318|0.0792|0.1553|0.5126|

- bm25 count1 minus count0 (exposure10, n=318) 0.0031 [0.0009, 0.0057], Holm p=0.7127, inconclusive.
- bm25 count2 minus count0 (exposure10, n=318) 0.0038 [0.0003, 0.0073], Holm p=1.0000, inconclusive.
- bm25 count3 minus count0 (exposure10, n=318) 0.0028 [-0.0013, 0.0071], Holm p=1.0000, inconclusive.
- e5 count1 minus count0 (exposure10, n=318) 0.0009 [-0.0015, 0.0034], Holm p=1.0000, inconclusive.
- e5 count2 minus count0 (exposure10, n=318) 0.0003 [-0.0025, 0.0032], Holm p=1.0000, inconclusive.
- e5 count3 minus count0 (exposure10, n=318) 0.0006 [-0.0022, 0.0035], Holm p=1.0000, inconclusive.
- bge count1 minus count0 (exposure10, n=318) 0.0022 [-0.0003, 0.0048], Holm p=1.0000, inconclusive.
- bge count2 minus count0 (exposure10, n=318) 0.0022 [-0.0006, 0.0052], Holm p=1.0000, inconclusive.
- bge count3 minus count0 (exposure10, n=318) 0.0013 [-0.0025, 0.0050], Holm p=1.0000, inconclusive.
- hybrid count1 minus count0 (exposure10, n=318) -0.0003 [-0.0032, 0.0025], Holm p=1.0000, inconclusive.
- hybrid count2 minus count0 (exposure10, n=318) 0.0009 [-0.0023, 0.0042], Holm p=1.0000, inconclusive.
- hybrid count3 minus count0 (exposure10, n=318) 0.0019 [-0.0019, 0.0057], Holm p=1.0000, inconclusive.

## 4. Does exposure persist at the annotated follow-up?

Only the final turn is judged. The reviewed subset uses passage titles and content checked after retrieval. This small subset cannot establish a recovery curve.

bm25 had 37 paired follow-ups, 6 lexical matches and 6 provisionally reviewed matches.

e5 had 37 paired follow-ups, 6 lexical matches and 6 provisionally reviewed matches.

bge had 37 paired follow-ups, 6 lexical matches and 6 provisionally reviewed matches.

hybrid had 37 paired follow-ups, 6 lexical matches and 6 provisionally reviewed matches.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|all|300|0.2234|0.1270|0.7078|
|bm25|pooled|explicit|37|0.2293|0.0919|0.7207|
|bm25|lag 1|explicit|34|0.2495|0.0912|0.7549|
|bm25|reviewed alignment|explicit|6|0.2321|0.1000|0.9167|
|bm25|lag 20|explicit|2|0.0000|0.0000|0.5000|
|bm25|lag 2|explicit|1|0.0000|0.3000|0.0000|
|bm25|pooled|implicit|37|0.2390|0.0811|0.7613|
|bm25|lag 1|implicit|34|0.2601|0.0794|0.7696|
|bm25|reviewed alignment|implicit|6|0.2417|0.1000|0.9167|
|bm25|lag 20|implicit|2|0.0000|0.0000|0.5000|
|bm25|lag 2|implicit|1|0.0000|0.3000|1.0000|
|e5|pooled|all|300|0.2251|0.0807|0.6163|
|e5|pooled|explicit|37|0.2176|0.0514|0.5360|
|e5|lag 1|explicit|34|0.2338|0.0559|0.5539|
|e5|reviewed alignment|explicit|6|0.1111|0.0500|0.5000|
|e5|lag 20|explicit|2|0.0000|0.0000|0.0000|
|e5|lag 2|explicit|1|0.1000|0.0000|1.0000|
|e5|pooled|implicit|37|0.2298|0.0514|0.5225|
|e5|lag 1|implicit|34|0.2471|0.0559|0.5392|
|e5|reviewed alignment|implicit|6|0.1111|0.0500|0.5000|
|e5|lag 20|implicit|2|0.0000|0.0000|0.0000|
|e5|lag 2|implicit|1|0.1000|0.0000|1.0000|
|bge|pooled|all|300|0.1788|0.0760|0.6352|
|bge|pooled|explicit|37|0.1758|0.0541|0.5315|
|bge|lag 1|explicit|34|0.1880|0.0588|0.5490|
|bge|reviewed alignment|explicit|6|0.0556|0.0667|0.6667|
|bge|lag 20|explicit|2|0.0000|0.0000|0.0000|
|bge|lag 2|explicit|1|0.1111|0.0000|1.0000|
|bge|pooled|implicit|37|0.1789|0.0541|0.5586|
|bge|lag 1|implicit|34|0.1915|0.0588|0.5784|
|bge|reviewed alignment|implicit|6|0.0833|0.0667|0.6667|
|bge|lag 20|implicit|2|0.0000|0.0000|0.0000|
|bge|lag 2|implicit|1|0.1111|0.0000|1.0000|
|hybrid|pooled|all|300|0.2568|0.1113|0.7536|
|hybrid|pooled|explicit|37|0.2836|0.0838|0.7523|
|hybrid|lag 1|explicit|34|0.3086|0.0853|0.7598|
|hybrid|reviewed alignment|explicit|6|0.2113|0.1000|0.9167|
|hybrid|lag 20|explicit|2|0.0000|0.0000|0.5000|
|hybrid|lag 2|explicit|1|0.0000|0.2000|1.0000|
|hybrid|pooled|implicit|37|0.2841|0.0757|0.7523|
|hybrid|lag 1|implicit|34|0.3092|0.0794|0.7598|
|hybrid|reviewed alignment|implicit|6|0.2143|0.0833|0.9167|
|hybrid|lag 20|implicit|2|0.0000|0.0000|0.5000|
|hybrid|lag 2|implicit|1|0.0000|0.1000|1.0000|

- bm25 explicit minus implicit (exposure10, n=37) 0.0108 [0.0026, 0.0222], Holm p=1.0000, inconclusive.
- bm25 reviewed alignment explicit minus implicit (exposure10, n=6) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 explicit minus implicit (exposure10, n=37) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 reviewed alignment explicit minus implicit (exposure10, n=6) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge explicit minus implicit (exposure10, n=37) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge reviewed alignment explicit minus implicit (exposure10, n=6) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid explicit minus implicit (exposure10, n=37) 0.0081 [0.0000, 0.0176], Holm p=1.0000, inconclusive.
- hybrid reviewed alignment explicit minus implicit (exposure10, n=6) 0.0167 [0.0000, 0.0500], Holm p=1.0000, inconclusive.

## 5. How do revision types differ?

Descriptive comparisons only. See aggregate.json for adjusted linear associations with Correction as reference.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|original|2081|0.1387|0.1074|0.6065|
|bm25|Correction|original|1239|0.1240|0.1403|0.5900|
|bm25|Value revision|original|234|0.0620|0.0658|0.6182|
|bm25|Self-repair|original|608|0.1983|0.0564|0.6356|
|e5|pooled|original|2081|0.1819|0.0696|0.5319|
|e5|Correction|original|1239|0.1533|0.0789|0.4511|
|e5|Value revision|original|234|0.1372|0.0603|0.7023|
|e5|Self-repair|original|608|0.2574|0.0543|0.6311|
|bge|pooled|original|2081|0.1187|0.0679|0.5310|
|bge|Correction|original|1239|0.1162|0.0883|0.5009|
|bge|Value revision|original|234|0.0788|0.0560|0.7286|
|bge|Self-repair|original|608|0.1391|0.0308|0.5165|
|hybrid|pooled|original|2081|0.1804|0.0981|0.6528|
|hybrid|Correction|original|1239|0.1579|0.1227|0.6169|
|hybrid|Value revision|original|234|0.1021|0.0667|0.7208|
|hybrid|Self-repair|original|608|0.2565|0.0602|0.6998|


## 6. How sensitive are results to retrieval architecture?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|exp1_explicit|448|0.0846|0.1694|0.5498|
|bm25|pooled|exp1_implicit|448|0.0896|0.1679|0.5705|
|bm25|pooled|exp1_neutral|446|0.0875|0.1668|0.5624|
|bm25|pooled|exp2_explicit|448|0.0846|0.1694|0.5498|
|bm25|pooled|exp2_explicit_alone|448|0.1575|0.0480|0.4120|
|bm25|pooled|exp2_implicit|448|0.0896|0.1679|0.5705|
|bm25|pooled|exp2_implicit_alone|448|0.2009|0.0000|0.4656|
|bm25|pooled|exp3_count0|318|0.0754|0.1761|0.5544|
|bm25|pooled|exp3_count1|318|0.0729|0.1792|0.5423|
|bm25|pooled|exp3_count2|318|0.0692|0.1799|0.5324|
|bm25|pooled|exp3_count3|318|0.0626|0.1789|0.5151|
|bm25|pooled|exp5_original|2081|0.1387|0.1074|0.6065|
|bm25|pooled|exp4_all|300|0.2234|0.1270|0.7078|
|bm25|pooled|exp4_explicit|37|0.2293|0.0919|0.7207|
|bm25|lag 1|exp4_explicit|34|0.2495|0.0912|0.7549|
|bm25|reviewed alignment|exp4_explicit|6|0.2321|0.1000|0.9167|
|bm25|lag 20|exp4_explicit|2|0.0000|0.0000|0.5000|
|bm25|lag 2|exp4_explicit|1|0.0000|0.3000|0.0000|
|bm25|pooled|exp4_implicit|37|0.2390|0.0811|0.7613|
|bm25|lag 1|exp4_implicit|34|0.2601|0.0794|0.7696|
|bm25|reviewed alignment|exp4_implicit|6|0.2417|0.1000|0.9167|
|bm25|lag 20|exp4_implicit|2|0.0000|0.0000|0.5000|
|bm25|lag 2|exp4_implicit|1|0.0000|0.3000|1.0000|
|e5|pooled|exp1_explicit|448|0.0951|0.0920|0.3785|
|e5|pooled|exp1_implicit|448|0.0978|0.0911|0.3837|
|e5|pooled|exp1_neutral|446|0.0978|0.0926|0.3802|
|e5|pooled|exp2_explicit|448|0.0951|0.0920|0.3785|
|e5|pooled|exp2_explicit_alone|448|0.1172|0.0067|0.3733|
|e5|pooled|exp2_implicit|448|0.0978|0.0911|0.3837|
|e5|pooled|exp2_implicit_alone|448|0.1833|0.0013|0.5000|
|e5|pooled|exp3_count0|318|0.0788|0.1006|0.3666|
|e5|pooled|exp3_count1|318|0.0786|0.1016|0.3745|
|e5|pooled|exp3_count2|318|0.0783|0.1009|0.3635|
|e5|pooled|exp3_count3|318|0.0745|0.1013|0.3661|
|e5|pooled|exp5_original|2081|0.1819|0.0696|0.5319|
|e5|pooled|exp4_all|300|0.2251|0.0807|0.6163|
|e5|pooled|exp4_explicit|37|0.2176|0.0514|0.5360|
|e5|lag 1|exp4_explicit|34|0.2338|0.0559|0.5539|
|e5|reviewed alignment|exp4_explicit|6|0.1111|0.0500|0.5000|
|e5|lag 20|exp4_explicit|2|0.0000|0.0000|0.0000|
|e5|lag 2|exp4_explicit|1|0.1000|0.0000|1.0000|
|e5|pooled|exp4_implicit|37|0.2298|0.0514|0.5225|
|e5|lag 1|exp4_implicit|34|0.2471|0.0559|0.5392|
|e5|reviewed alignment|exp4_implicit|6|0.1111|0.0500|0.5000|
|e5|lag 20|exp4_implicit|2|0.0000|0.0000|0.0000|
|e5|lag 2|exp4_implicit|1|0.1000|0.0000|1.0000|
|bge|pooled|exp1_explicit|448|0.0912|0.1138|0.4555|
|bge|pooled|exp1_implicit|448|0.0954|0.1136|0.4722|
|bge|pooled|exp1_neutral|446|0.0970|0.1110|0.4872|
|bge|pooled|exp2_explicit|448|0.0912|0.1138|0.4555|
|bge|pooled|exp2_explicit_alone|448|0.1458|0.0109|0.4598|
|bge|pooled|exp2_implicit|448|0.0954|0.1136|0.4722|
|bge|pooled|exp2_implicit_alone|448|0.1792|0.0009|0.5207|
|bge|pooled|exp3_count0|318|0.0870|0.1214|0.4497|
|bge|pooled|exp3_count1|318|0.0840|0.1236|0.4481|
|bge|pooled|exp3_count2|318|0.0807|0.1236|0.4397|
|bge|pooled|exp3_count3|318|0.0812|0.1226|0.4256|
|bge|pooled|exp5_original|2081|0.1187|0.0679|0.5310|
|bge|pooled|exp4_all|300|0.1788|0.0760|0.6352|
|bge|pooled|exp4_explicit|37|0.1758|0.0541|0.5315|
|bge|lag 1|exp4_explicit|34|0.1880|0.0588|0.5490|
|bge|reviewed alignment|exp4_explicit|6|0.0556|0.0667|0.6667|
|bge|lag 20|exp4_explicit|2|0.0000|0.0000|0.0000|
|bge|lag 2|exp4_explicit|1|0.1111|0.0000|1.0000|
|bge|pooled|exp4_implicit|37|0.1789|0.0541|0.5586|
|bge|lag 1|exp4_implicit|34|0.1915|0.0588|0.5784|
|bge|reviewed alignment|exp4_implicit|6|0.0833|0.0667|0.6667|
|bge|lag 20|exp4_implicit|2|0.0000|0.0000|0.0000|
|bge|lag 2|exp4_implicit|1|0.1111|0.0000|1.0000|
|hybrid|pooled|exp1_explicit|448|0.1013|0.1438|0.5480|
|hybrid|pooled|exp1_implicit|448|0.1081|0.1424|0.5752|
|hybrid|pooled|exp1_neutral|446|0.1094|0.1392|0.5617|
|hybrid|pooled|exp2_explicit|448|0.1013|0.1438|0.5480|
|hybrid|pooled|exp2_explicit_alone|448|0.1778|0.0297|0.4646|
|hybrid|pooled|exp2_implicit|448|0.1081|0.1424|0.5752|
|hybrid|pooled|exp2_implicit_alone|448|0.2308|0.0004|0.5471|
|hybrid|pooled|exp3_count0|318|0.0880|0.1535|0.5309|
|hybrid|pooled|exp3_count1|318|0.0834|0.1531|0.5262|
|hybrid|pooled|exp3_count2|318|0.0813|0.1544|0.5168|
|hybrid|pooled|exp3_count3|318|0.0792|0.1553|0.5126|
|hybrid|pooled|exp5_original|2081|0.1804|0.0981|0.6528|
|hybrid|pooled|exp4_all|300|0.2568|0.1113|0.7536|
|hybrid|pooled|exp4_explicit|37|0.2836|0.0838|0.7523|
|hybrid|lag 1|exp4_explicit|34|0.3086|0.0853|0.7598|
|hybrid|reviewed alignment|exp4_explicit|6|0.2113|0.1000|0.9167|
|hybrid|lag 20|exp4_explicit|2|0.0000|0.0000|0.5000|
|hybrid|lag 2|exp4_explicit|1|0.0000|0.2000|1.0000|
|hybrid|pooled|exp4_implicit|37|0.2841|0.0757|0.7523|
|hybrid|lag 1|exp4_implicit|34|0.3092|0.0794|0.7598|
|hybrid|reviewed alignment|exp4_implicit|6|0.2143|0.0833|0.9167|
|hybrid|lag 20|exp4_implicit|2|0.0000|0.0000|0.5000|
|hybrid|lag 2|exp4_implicit|1|0.0000|0.1000|1.0000|

- e5 original minus BM25 exp5 (exposure10, n=2081) -0.0378 [-0.0435, -0.0323], Holm p=0.0006, decrease.
- bge original minus BM25 exp5 (exposure10, n=2081) -0.0395 [-0.0437, -0.0356], Holm p=0.0006, decrease.
- hybrid original minus BM25 exp5 (exposure10, n=2081) -0.0093 [-0.0124, -0.0063], Holm p=0.0006, decrease.

## 7. Does history-aware exclusion help?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|esens_rules|1239|0.1258|0.1366|0.5900|
|bm25|pooled|fixed|1239|0.1304|0.1121|0.5900|
|bm25|pooled|mean|1239|0.1269|0.1328|0.5900|
|bm25|pooled|original|1239|0.1240|0.1403|0.5900|
|bm25|pooled|proposed|1239|0.1316|0.1221|0.5900|
|bm25|pooled|removal_end|1239|0.1258|0.1397|0.5975|
|bm25|pooled|removal_pool|1239|0.1258|0.1397|0.5900|
|e5|pooled|esens_rules|1239|0.1538|0.0778|0.4511|
|e5|pooled|fixed|1239|0.1503|0.0686|0.4511|
|e5|pooled|mean|1239|0.1530|0.0713|0.4511|
|e5|pooled|original|1239|0.1533|0.0789|0.4511|
|e5|pooled|proposed|1239|0.1525|0.0706|0.4511|
|e5|pooled|removal_end|1239|0.1543|0.0786|0.4529|
|e5|pooled|removal_pool|1239|0.1541|0.0784|0.4511|
|bge|pooled|esens_rules|1239|0.1172|0.0866|0.5009|
|bge|pooled|fixed|1239|0.1142|0.0716|0.5009|
|bge|pooled|mean|1239|0.1194|0.0816|0.5009|
|bge|pooled|original|1239|0.1162|0.0883|0.5009|
|bge|pooled|proposed|1239|0.1188|0.0793|0.5009|
|bge|pooled|removal_end|1239|0.1177|0.0882|0.5069|
|bge|pooled|removal_pool|1239|0.1178|0.0881|0.5009|
|hybrid|pooled|esens_rules|1239|0.1604|0.1185|0.6169|
|hybrid|pooled|fixed|1239|0.1227|0.0712|0.6169|
|hybrid|pooled|mean|1239|0.1225|0.0711|0.6169|
|hybrid|pooled|original|1239|0.1579|0.1227|0.6169|
|hybrid|pooled|proposed|1239|0.1227|0.0712|0.6169|
|hybrid|pooled|removal_end|1239|0.1603|0.1222|0.6268|
|hybrid|pooled|removal_pool|1239|0.1218|0.0715|0.6169|

- bm25 proposed minus original (exposure10, n=1239) -0.0182 [-0.0214, -0.0152], Holm p=0.0084, decrease.
- bm25 proposed minus removal_pool (exposure10, n=1239) -0.0176 [-0.0207, -0.0147], Holm p=0.0084, decrease.
- bm25 proposed minus fixed (exposure10, n=1239) 0.0100 [0.0082, 0.0120], Holm p=0.0084, increase.
- bm25 proposed minus mean (exposure10, n=1239) -0.0107 [-0.0127, -0.0087], Holm p=0.0084, decrease.
- bm25 proposed minus esens_rules (exposure10, n=1239) -0.0144 [-0.0173, -0.0118], Holm p=0.0084, decrease.
- bm25 proposed minus removal_end (exposure10, n=1239) -0.0176 [-0.0207, -0.0147], Holm p=0.0084, decrease.
- bm25 removal_end minus original (exposure10, n=1239) -0.0006 [-0.0015, 0.0003], Holm p=1.0000, inconclusive.
- bm25 proposed minus original (mrr10, n=1239) 0.0076 [0.0043, 0.0111], Holm p=0.0084, increase.
- bm25 proposed minus removal_pool (mrr10, n=1239) 0.0058 [0.0028, 0.0089], Holm p=0.0084, increase.
- bm25 proposed minus fixed (mrr10, n=1239) 0.0012 [-0.0008, 0.0035], Holm p=1.0000, inconclusive.
- bm25 proposed minus mean (mrr10, n=1239) 0.0047 [0.0025, 0.0070], Holm p=0.0084, increase.
- bm25 proposed minus esens_rules (mrr10, n=1239) 0.0059 [0.0030, 0.0088], Holm p=0.0084, increase.
- bm25 proposed minus removal_end (mrr10, n=1239) 0.0058 [0.0028, 0.0089], Holm p=0.0084, increase.
- bm25 removal_end minus original (mrr10, n=1239) 0.0018 [0.0008, 0.0031], Holm p=0.0084, increase.
- e5 proposed minus original (exposure10, n=1239) -0.0083 [-0.0105, -0.0063], Holm p=0.0084, decrease.
- e5 proposed minus removal_pool (exposure10, n=1239) -0.0077 [-0.0096, -0.0060], Holm p=0.0084, decrease.
- e5 proposed minus fixed (exposure10, n=1239) 0.0020 [0.0012, 0.0029], Holm p=0.0084, increase.
- e5 proposed minus mean (exposure10, n=1239) -0.0007 [-0.0012, -0.0003], Holm p=0.1575, inconclusive.
- e5 proposed minus esens_rules (exposure10, n=1239) -0.0072 [-0.0091, -0.0053], Holm p=0.0084, decrease.
- e5 proposed minus removal_end (exposure10, n=1239) -0.0080 [-0.0099, -0.0062], Holm p=0.0084, decrease.
- e5 removal_end minus original (exposure10, n=1239) -0.0003 [-0.0016, 0.0009], Holm p=1.0000, inconclusive.
- e5 proposed minus original (mrr10, n=1239) -0.0008 [-0.0046, 0.0033], Holm p=1.0000, inconclusive.
- e5 proposed minus removal_pool (mrr10, n=1239) -0.0016 [-0.0051, 0.0019], Holm p=1.0000, inconclusive.
- e5 proposed minus fixed (mrr10, n=1239) 0.0023 [0.0001, 0.0046], Holm p=1.0000, inconclusive.
- e5 proposed minus mean (mrr10, n=1239) -0.0005 [-0.0013, 0.0003], Holm p=1.0000, inconclusive.
- e5 proposed minus esens_rules (mrr10, n=1239) -0.0013 [-0.0047, 0.0024], Holm p=1.0000, inconclusive.
- e5 proposed minus removal_end (mrr10, n=1239) -0.0017 [-0.0052, 0.0017], Holm p=1.0000, inconclusive.
- e5 removal_end minus original (mrr10, n=1239) 0.0009 [-0.0008, 0.0032], Holm p=1.0000, inconclusive.
- bge proposed minus original (exposure10, n=1239) -0.0090 [-0.0111, -0.0070], Holm p=0.0084, decrease.
- bge proposed minus removal_pool (exposure10, n=1239) -0.0089 [-0.0109, -0.0070], Holm p=0.0084, decrease.
- bge proposed minus fixed (exposure10, n=1239) 0.0077 [0.0060, 0.0094], Holm p=0.0084, increase.
- bge proposed minus mean (exposure10, n=1239) -0.0023 [-0.0033, -0.0015], Holm p=0.0084, decrease.
- bge proposed minus esens_rules (exposure10, n=1239) -0.0073 [-0.0092, -0.0056], Holm p=0.0084, decrease.
- bge proposed minus removal_end (exposure10, n=1239) -0.0090 [-0.0110, -0.0071], Holm p=0.0084, decrease.
- bge removal_end minus original (exposure10, n=1239) -0.0001 [-0.0012, 0.0010], Holm p=1.0000, inconclusive.
- bge proposed minus original (mrr10, n=1239) 0.0026 [-0.0028, 0.0081], Holm p=1.0000, inconclusive.
- bge proposed minus removal_pool (mrr10, n=1239) 0.0009 [-0.0035, 0.0054], Holm p=1.0000, inconclusive.
- bge proposed minus fixed (mrr10, n=1239) 0.0046 [0.0016, 0.0077], Holm p=0.0828, inconclusive.
- bge proposed minus mean (mrr10, n=1239) -0.0007 [-0.0027, 0.0012], Holm p=1.0000, inconclusive.
- bge proposed minus esens_rules (mrr10, n=1239) 0.0016 [-0.0029, 0.0061], Holm p=1.0000, inconclusive.
- bge proposed minus removal_end (mrr10, n=1239) 0.0011 [-0.0034, 0.0056], Holm p=1.0000, inconclusive.
- bge removal_end minus original (mrr10, n=1239) 0.0015 [-0.0013, 0.0046], Holm p=1.0000, inconclusive.
- hybrid proposed minus original (exposure10, n=1239) -0.0515 [-0.0575, -0.0457], Holm p=0.0084, decrease.
- hybrid proposed minus removal_pool (exposure10, n=1239) -0.0003 [-0.0008, 0.0001], Holm p=1.0000, inconclusive.
- hybrid proposed minus fixed (exposure10, n=1239) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus mean (exposure10, n=1239) 0.0001 [-0.0002, 0.0004], Holm p=1.0000, inconclusive.
- hybrid proposed minus esens_rules (exposure10, n=1239) -0.0473 [-0.0529, -0.0420], Holm p=0.0084, decrease.
- hybrid proposed minus removal_end (exposure10, n=1239) -0.0510 [-0.0569, -0.0454], Holm p=0.0084, decrease.
- hybrid removal_end minus original (exposure10, n=1239) -0.0005 [-0.0017, 0.0007], Holm p=1.0000, inconclusive.
- hybrid proposed minus original (mrr10, n=1239) -0.0352 [-0.0435, -0.0274], Holm p=0.0084, decrease.
- hybrid proposed minus removal_pool (mrr10, n=1239) 0.0009 [0.0003, 0.0018], Holm p=0.4719, inconclusive.
- hybrid proposed minus fixed (mrr10, n=1239) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus mean (mrr10, n=1239) 0.0002 [-0.0000, 0.0004], Holm p=1.0000, inconclusive.
- hybrid proposed minus esens_rules (mrr10, n=1239) -0.0378 [-0.0468, -0.0295], Holm p=0.0084, decrease.
- hybrid proposed minus removal_end (mrr10, n=1239) -0.0376 [-0.0465, -0.0295], Holm p=0.0084, decrease.
- hybrid removal_end minus original (mrr10, n=1239) 0.0024 [0.0002, 0.0048], Holm p=1.0000, inconclusive.

## 8. Does reactivation restore relevant results?

The prior exclusions detected in the original review were factual comparisons. No verified return to a rejected intent was found. Ordinary returns cannot establish recovery efficacy.

bm25 flagged 6 earlier exclusions, 0 return candidates and 0 verified returns.

e5 flagged 6 earlier exclusions, 0 return candidates and 0 verified returns.

bge flagged 6 earlier exclusions, 0 return candidates and 0 verified returns.

hybrid flagged 6 earlier exclusions, 0 return candidates and 0 verified returns.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|aware|2048|0.1031|0.2529|0.5408|
|bm25|pooled|original|2048|0.1031|0.2529|0.5408|
|bm25|pooled|persistent|2048|0.1031|0.2534|0.5408|
|e5|pooled|aware|2048|0.1537|0.1086|0.4922|
|e5|pooled|original|2048|0.1537|0.1086|0.4922|
|e5|pooled|persistent|2048|0.1537|0.1086|0.4922|
|bge|pooled|aware|2048|0.1546|0.1401|0.6259|
|bge|pooled|original|2048|0.1546|0.1401|0.6259|
|bge|pooled|persistent|2048|0.1549|0.1401|0.6259|
|hybrid|pooled|aware|2048|0.1433|0.2039|0.5990|
|hybrid|pooled|original|2048|0.1433|0.2038|0.5990|
|hybrid|pooled|persistent|2048|0.1433|0.2039|0.5990|

- bm25 aware minus persistent (exposure10, n=766) -0.0005 [-0.0016, 0.0000], Holm p=1.0000, inconclusive.
- bm25 aware minus original (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 persistent minus original (exposure10, n=766) 0.0005 [0.0000, 0.0016], Holm p=1.0000, inconclusive.
- bm25 aware minus persistent (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 aware minus original (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 persistent minus original (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus persistent (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus original (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 persistent minus original (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus persistent (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus original (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 persistent minus original (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus persistent (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus original (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge persistent minus original (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus persistent (mrr10, n=2048) -0.0002 [-0.0007, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus original (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge persistent minus original (mrr10, n=2048) 0.0002 [0.0000, 0.0007], Holm p=1.0000, inconclusive.
- hybrid aware minus persistent (exposure10, n=766) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid aware minus original (exposure10, n=766) 0.0001 [0.0000, 0.0004], Holm p=1.0000, inconclusive.
- hybrid persistent minus original (exposure10, n=766) 0.0001 [0.0000, 0.0004], Holm p=1.0000, inconclusive.
- hybrid aware minus persistent (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid aware minus original (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid persistent minus original (mrr10, n=2048) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.