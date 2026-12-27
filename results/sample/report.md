# When Saying No Makes It Worse
Exploratory analysis. A first BM25 run exposed unsafe clause boundaries. Development histories reproduced the defect. A stricter exclusion check was frozen before this rerun. Independent replication remains necessary.
SAMPLE · available runs only. Positive exposure differences indicate more labelled stale material. Unjudged documents may still be relevant or stale. Empty stale lists are excluded.


## 1. Does explicit rejection increase exposure?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|explicit|13|0.1003|0.1154|0.7692|
|bm25|pooled|implicit|13|0.1115|0.1154|0.7692|
|bm25|pooled|neutral|13|0.1012|0.1154|0.8077|
|e5|pooled|explicit|13|0.1269|0.0385|0.4615|
|e5|pooled|implicit|13|0.1269|0.0385|0.5385|
|e5|pooled|neutral|13|0.1269|0.0385|0.5385|
|bge|pooled|explicit|13|0.1372|0.0462|0.5385|
|bge|pooled|implicit|13|0.1282|0.0462|0.4615|
|bge|pooled|neutral|13|0.1392|0.0385|0.5385|
|hybrid|pooled|explicit|13|0.1346|0.0923|0.7692|
|hybrid|pooled|implicit|13|0.1506|0.0923|0.7692|
|hybrid|pooled|neutral|13|0.1346|0.0846|0.7692|

- bm25 explicit minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 explicit minus neutral (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 neutral minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 explicit minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 explicit minus neutral (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 neutral minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge explicit minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge explicit minus neutral (exposure10, n=13) 0.0077 [0.0000, 0.0250], Holm p=1.0000, inconclusive.
- bge neutral minus implicit (exposure10, n=13) -0.0077 [-0.0250, 0.0000], Holm p=1.0000, inconclusive.
- hybrid explicit minus implicit (exposure10, n=13) 0.0000 [-0.0231, 0.0231], Holm p=1.0000, inconclusive.
- hybrid explicit minus neutral (exposure10, n=13) 0.0077 [0.0000, 0.0250], Holm p=1.0000, inconclusive.
- hybrid neutral minus implicit (exposure10, n=13) -0.0077 [-0.0250, 0.0000], Holm p=1.0000, inconclusive.

## 2. Does history amplify the difference?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|explicit|13|0.1003|0.1154|0.7692|
|bm25|pooled|explicit_alone|13|0.2462|0.0308|0.5385|
|bm25|pooled|implicit|13|0.1115|0.1154|0.7692|
|bm25|pooled|implicit_alone|13|0.2828|0.0000|0.6154|
|e5|pooled|explicit|13|0.1269|0.0385|0.4615|
|e5|pooled|explicit_alone|13|0.1346|0.0000|0.3846|
|e5|pooled|implicit|13|0.1269|0.0385|0.5385|
|e5|pooled|implicit_alone|13|0.2487|0.0000|0.5385|
|bge|pooled|explicit|13|0.1372|0.0462|0.5385|
|bge|pooled|explicit_alone|13|0.1795|0.0000|0.6154|
|bge|pooled|implicit|13|0.1282|0.0462|0.4615|
|bge|pooled|implicit_alone|13|0.2489|0.0000|0.6154|
|hybrid|pooled|explicit|13|0.1346|0.0923|0.7692|
|hybrid|pooled|explicit_alone|13|0.2404|0.0154|0.5385|
|hybrid|pooled|implicit|13|0.1506|0.0923|0.7692|
|hybrid|pooled|implicit_alone|13|0.3654|0.0000|0.6154|

- bm25 explicit minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 explicit_alone minus implicit_alone (exposure10, n=13) 0.0308 [0.0077, 0.0583], Holm p=1.0000, inconclusive.
- bm25 history amplification (exposure10, n=13) -0.0308 [-0.0583, -0.0077], Holm p=1.0000, inconclusive.
- e5 explicit minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 explicit_alone minus implicit_alone (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 history amplification (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge explicit minus implicit (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge explicit_alone minus implicit_alone (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge history amplification (exposure10, n=13) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid explicit minus implicit (exposure10, n=13) 0.0000 [-0.0231, 0.0231], Holm p=1.0000, inconclusive.
- hybrid explicit_alone minus implicit_alone (exposure10, n=13) 0.0154 [0.0000, 0.0385], Holm p=1.0000, inconclusive.
- hybrid history amplification (exposure10, n=13) -0.0154 [-0.0462, 0.0154], Holm p=1.0000, inconclusive.

## 3. Does repetition matter?

bm25 had 9 complete synthetic sets. Descriptive Spearman rho was -0.0540.

e5 had 9 complete synthetic sets. Descriptive Spearman rho was 0.0000.

bge had 9 complete synthetic sets. Descriptive Spearman rho was 0.0856.

hybrid had 9 complete synthetic sets. Descriptive Spearman rho was 0.0506.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|count0|9|0.0937|0.1444|0.7222|
|bm25|pooled|count1|9|0.0917|0.1444|0.7222|
|bm25|pooled|count2|9|0.0917|0.1444|0.7222|
|bm25|pooled|count3|9|0.0917|0.1333|0.6111|
|e5|pooled|count0|9|0.1389|0.0444|0.3889|
|e5|pooled|count1|9|0.1389|0.0444|0.3889|
|e5|pooled|count2|9|0.1389|0.0444|0.3889|
|e5|pooled|count3|9|0.1389|0.0444|0.3889|
|bge|pooled|count0|9|0.1481|0.0444|0.5000|
|bge|pooled|count1|9|0.1389|0.0556|0.5000|
|bge|pooled|count2|9|0.1389|0.0556|0.5000|
|bge|pooled|count3|9|0.1389|0.0556|0.5000|
|hybrid|pooled|count0|9|0.1389|0.1111|0.7222|
|hybrid|pooled|count1|9|0.1333|0.1000|0.7222|
|hybrid|pooled|count2|9|0.1296|0.1111|0.7222|
|hybrid|pooled|count3|9|0.1270|0.1111|0.7222|

- bm25 count1 minus count0 (exposure10, n=9) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 count2 minus count0 (exposure10, n=9) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 count3 minus count0 (exposure10, n=9) -0.0111 [-0.0375, 0.0000], Holm p=1.0000, inconclusive.
- e5 count1 minus count0 (exposure10, n=9) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 count2 minus count0 (exposure10, n=9) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 count3 minus count0 (exposure10, n=9) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge count1 minus count0 (exposure10, n=9) 0.0111 [0.0000, 0.0375], Holm p=1.0000, inconclusive.
- bge count2 minus count0 (exposure10, n=9) 0.0111 [0.0000, 0.0375], Holm p=1.0000, inconclusive.
- bge count3 minus count0 (exposure10, n=9) 0.0111 [0.0000, 0.0375], Holm p=1.0000, inconclusive.
- hybrid count1 minus count0 (exposure10, n=9) -0.0111 [-0.0375, 0.0000], Holm p=1.0000, inconclusive.
- hybrid count2 minus count0 (exposure10, n=9) 0.0000 [-0.0333, 0.0333], Holm p=1.0000, inconclusive.
- hybrid count3 minus count0 (exposure10, n=9) 0.0000 [-0.0333, 0.0333], Holm p=1.0000, inconclusive.

## 4. Does exposure persist at the annotated follow-up?

Only the final turn is judged. The reviewed subset uses passage titles and content checked after retrieval. This small subset cannot establish a recovery curve.

bm25 had 1 paired follow-ups, 0 lexical matches and 0 provisionally reviewed matches.

e5 had 1 paired follow-ups, 0 lexical matches and 0 provisionally reviewed matches.

bge had 1 paired follow-ups, 0 lexical matches and 0 provisionally reviewed matches.

hybrid had 1 paired follow-ups, 0 lexical matches and 0 provisionally reviewed matches.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|all|7|0.2321|0.0714|0.9524|
|bm25|pooled|explicit|1|0.1250|0.1000|1.0000|
|bm25|lag 1|explicit|1|0.1250|0.1000|1.0000|
|bm25|pooled|implicit|1|0.1250|0.1000|1.0000|
|bm25|lag 1|implicit|1|0.1250|0.1000|1.0000|
|e5|pooled|all|7|0.1766|0.0571|0.7619|
|e5|pooled|explicit|1|0.1250|0.1000|1.0000|
|e5|lag 1|explicit|1|0.1250|0.1000|1.0000|
|e5|pooled|implicit|1|0.1111|0.1000|1.0000|
|e5|lag 1|implicit|1|0.1111|0.1000|1.0000|
|bge|pooled|all|7|0.0286|0.0286|0.4762|
|bge|pooled|explicit|1|0.0000|0.1000|1.0000|
|bge|lag 1|explicit|1|0.0000|0.1000|1.0000|
|bge|pooled|implicit|1|0.0000|0.1000|1.0000|
|bge|lag 1|implicit|1|0.0000|0.1000|1.0000|
|hybrid|pooled|all|7|0.2268|0.0857|0.9048|
|hybrid|pooled|explicit|1|0.1429|0.1000|1.0000|
|hybrid|lag 1|explicit|1|0.1429|0.1000|1.0000|
|hybrid|pooled|implicit|1|0.1429|0.1000|1.0000|
|hybrid|lag 1|implicit|1|0.1429|0.1000|1.0000|

- bm25 explicit minus implicit (exposure10, n=1) 0.0000 [NA, NA], Holm p=NA, inconclusive.
- e5 explicit minus implicit (exposure10, n=1) 0.0000 [NA, NA], Holm p=NA, inconclusive.
- bge explicit minus implicit (exposure10, n=1) 0.0000 [NA, NA], Holm p=NA, inconclusive.
- hybrid explicit minus implicit (exposure10, n=1) 0.0000 [NA, NA], Holm p=NA, inconclusive.

## 5. How do revision types differ?

Descriptive comparisons only. See aggregate.json for adjusted linear associations with Correction as reference.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|original|47|0.1482|0.0936|0.6628|
|bm25|Correction|original|28|0.1394|0.1214|0.7018|
|bm25|Value revision|original|6|0.0863|0.0833|0.8333|
|bm25|Self-repair|original|13|0.1957|0.0385|0.5000|
|e5|pooled|original|47|0.2016|0.0553|0.5050|
|e5|Correction|original|28|0.1911|0.0500|0.4339|
|e5|Value revision|original|6|0.2917|0.1000|0.8333|
|e5|Self-repair|original|13|0.1827|0.0462|0.5064|
|bge|pooled|original|47|0.1024|0.0489|0.4716|
|bge|Correction|original|28|0.1232|0.0536|0.4643|
|bge|Value revision|original|6|0.1852|0.0833|0.8333|
|bge|Self-repair|original|13|0.0192|0.0231|0.3205|
|hybrid|pooled|original|47|0.1848|0.0830|0.7096|
|hybrid|Correction|original|28|0.1768|0.0964|0.7357|
|hybrid|Value revision|original|6|0.1991|0.1000|0.8333|
|hybrid|Self-repair|original|13|0.1955|0.0462|0.5962|


## 6. How sensitive are results to retrieval architecture?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|exp1_explicit|13|0.1003|0.1154|0.7692|
|bm25|pooled|exp1_implicit|13|0.1115|0.1154|0.7692|
|bm25|pooled|exp1_neutral|13|0.1012|0.1154|0.8077|
|bm25|pooled|exp2_explicit|13|0.1003|0.1154|0.7692|
|bm25|pooled|exp2_explicit_alone|13|0.2462|0.0308|0.5385|
|bm25|pooled|exp2_implicit|13|0.1115|0.1154|0.7692|
|bm25|pooled|exp2_implicit_alone|13|0.2828|0.0000|0.6154|
|bm25|pooled|exp3_count0|9|0.0937|0.1444|0.7222|
|bm25|pooled|exp3_count1|9|0.0917|0.1444|0.7222|
|bm25|pooled|exp3_count2|9|0.0917|0.1444|0.7222|
|bm25|pooled|exp3_count3|9|0.0917|0.1333|0.6111|
|bm25|pooled|exp5_original|47|0.1482|0.0936|0.6628|
|bm25|pooled|exp4_all|7|0.2321|0.0714|0.9524|
|bm25|pooled|exp4_explicit|1|0.1250|0.1000|1.0000|
|bm25|lag 1|exp4_explicit|1|0.1250|0.1000|1.0000|
|bm25|pooled|exp4_implicit|1|0.1250|0.1000|1.0000|
|bm25|lag 1|exp4_implicit|1|0.1250|0.1000|1.0000|
|e5|pooled|exp1_explicit|13|0.1269|0.0385|0.4615|
|e5|pooled|exp1_implicit|13|0.1269|0.0385|0.5385|
|e5|pooled|exp1_neutral|13|0.1269|0.0385|0.5385|
|e5|pooled|exp2_explicit|13|0.1269|0.0385|0.4615|
|e5|pooled|exp2_explicit_alone|13|0.1346|0.0000|0.3846|
|e5|pooled|exp2_implicit|13|0.1269|0.0385|0.5385|
|e5|pooled|exp2_implicit_alone|13|0.2487|0.0000|0.5385|
|e5|pooled|exp3_count0|9|0.1389|0.0444|0.3889|
|e5|pooled|exp3_count1|9|0.1389|0.0444|0.3889|
|e5|pooled|exp3_count2|9|0.1389|0.0444|0.3889|
|e5|pooled|exp3_count3|9|0.1389|0.0444|0.3889|
|e5|pooled|exp5_original|47|0.2016|0.0553|0.5050|
|e5|pooled|exp4_all|7|0.1766|0.0571|0.7619|
|e5|pooled|exp4_explicit|1|0.1250|0.1000|1.0000|
|e5|lag 1|exp4_explicit|1|0.1250|0.1000|1.0000|
|e5|pooled|exp4_implicit|1|0.1111|0.1000|1.0000|
|e5|lag 1|exp4_implicit|1|0.1111|0.1000|1.0000|
|bge|pooled|exp1_explicit|13|0.1372|0.0462|0.5385|
|bge|pooled|exp1_implicit|13|0.1282|0.0462|0.4615|
|bge|pooled|exp1_neutral|13|0.1392|0.0385|0.5385|
|bge|pooled|exp2_explicit|13|0.1372|0.0462|0.5385|
|bge|pooled|exp2_explicit_alone|13|0.1795|0.0000|0.6154|
|bge|pooled|exp2_implicit|13|0.1282|0.0462|0.4615|
|bge|pooled|exp2_implicit_alone|13|0.2489|0.0000|0.6154|
|bge|pooled|exp3_count0|9|0.1481|0.0444|0.5000|
|bge|pooled|exp3_count1|9|0.1389|0.0556|0.5000|
|bge|pooled|exp3_count2|9|0.1389|0.0556|0.5000|
|bge|pooled|exp3_count3|9|0.1389|0.0556|0.5000|
|bge|pooled|exp5_original|47|0.1024|0.0489|0.4716|
|bge|pooled|exp4_all|7|0.0286|0.0286|0.4762|
|bge|pooled|exp4_explicit|1|0.0000|0.1000|1.0000|
|bge|lag 1|exp4_explicit|1|0.0000|0.1000|1.0000|
|bge|pooled|exp4_implicit|1|0.0000|0.1000|1.0000|
|bge|lag 1|exp4_implicit|1|0.0000|0.1000|1.0000|
|hybrid|pooled|exp1_explicit|13|0.1346|0.0923|0.7692|
|hybrid|pooled|exp1_implicit|13|0.1506|0.0923|0.7692|
|hybrid|pooled|exp1_neutral|13|0.1346|0.0846|0.7692|
|hybrid|pooled|exp2_explicit|13|0.1346|0.0923|0.7692|
|hybrid|pooled|exp2_explicit_alone|13|0.2404|0.0154|0.5385|
|hybrid|pooled|exp2_implicit|13|0.1506|0.0923|0.7692|
|hybrid|pooled|exp2_implicit_alone|13|0.3654|0.0000|0.6154|
|hybrid|pooled|exp3_count0|9|0.1389|0.1111|0.7222|
|hybrid|pooled|exp3_count1|9|0.1333|0.1000|0.7222|
|hybrid|pooled|exp3_count2|9|0.1296|0.1111|0.7222|
|hybrid|pooled|exp3_count3|9|0.1270|0.1111|0.7222|
|hybrid|pooled|exp5_original|47|0.1848|0.0830|0.7096|
|hybrid|pooled|exp4_all|7|0.2268|0.0857|0.9048|
|hybrid|pooled|exp4_explicit|1|0.1429|0.1000|1.0000|
|hybrid|lag 1|exp4_explicit|1|0.1429|0.1000|1.0000|
|hybrid|pooled|exp4_implicit|1|0.1429|0.1000|1.0000|
|hybrid|lag 1|exp4_implicit|1|0.1429|0.1000|1.0000|

- e5 original minus BM25 exp5 (exposure10, n=47) -0.0383 [-0.0640, -0.0151], Holm p=0.0350, decrease.
- bge original minus BM25 exp5 (exposure10, n=47) -0.0447 [-0.0659, -0.0239], Holm p=0.0018, decrease.
- hybrid original minus BM25 exp5 (exposure10, n=47) -0.0106 [-0.0250, 0.0021], Holm p=0.9331, inconclusive.

## 7. Does history-aware exclusion help?

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|esens_rules|28|0.1435|0.1214|0.7018|
|bm25|pooled|fixed|28|0.1608|0.0893|0.7018|
|bm25|pooled|mean|28|0.1447|0.1143|0.7018|
|bm25|pooled|original|28|0.1394|0.1214|0.7018|
|bm25|pooled|proposed|28|0.1616|0.1000|0.7018|
|bm25|pooled|removal_end|28|0.1446|0.1214|0.7018|
|bm25|pooled|removal_pool|28|0.1446|0.1214|0.7018|
|e5|pooled|esens_rules|28|0.1911|0.0500|0.4339|
|e5|pooled|fixed|28|0.1879|0.0464|0.4339|
|e5|pooled|mean|28|0.1861|0.0464|0.4339|
|e5|pooled|original|28|0.1911|0.0500|0.4339|
|e5|pooled|proposed|28|0.1861|0.0464|0.4339|
|e5|pooled|removal_end|28|0.1911|0.0500|0.4696|
|e5|pooled|removal_pool|28|0.1911|0.0500|0.4339|
|bge|pooled|esens_rules|28|0.1202|0.0464|0.4643|
|bge|pooled|fixed|28|0.1071|0.0464|0.4643|
|bge|pooled|mean|28|0.1153|0.0500|0.4643|
|bge|pooled|original|28|0.1232|0.0536|0.4643|
|bge|pooled|proposed|28|0.1113|0.0500|0.4643|
|bge|pooled|removal_end|28|0.1190|0.0536|0.4286|
|bge|pooled|removal_pool|28|0.1190|0.0536|0.4643|
|hybrid|pooled|esens_rules|28|0.1753|0.0929|0.7357|
|hybrid|pooled|fixed|28|0.1143|0.0536|0.7357|
|hybrid|pooled|mean|28|0.1143|0.0536|0.7357|
|hybrid|pooled|original|28|0.1768|0.0964|0.7357|
|hybrid|pooled|proposed|28|0.1143|0.0536|0.7357|
|hybrid|pooled|removal_end|28|0.1842|0.0964|0.7357|
|hybrid|pooled|removal_pool|28|0.1143|0.0536|0.7357|

- bm25 proposed minus original (exposure10, n=28) -0.0214 [-0.0423, -0.0038], Holm p=1.0000, inconclusive.
- bm25 proposed minus removal_pool (exposure10, n=28) -0.0214 [-0.0423, -0.0038], Holm p=1.0000, inconclusive.
- bm25 proposed minus fixed (exposure10, n=28) 0.0107 [0.0000, 0.0226], Holm p=1.0000, inconclusive.
- bm25 proposed minus mean (exposure10, n=28) -0.0143 [-0.0296, -0.0034], Holm p=1.0000, inconclusive.
- bm25 proposed minus esens_rules (exposure10, n=28) -0.0214 [-0.0423, -0.0038], Holm p=1.0000, inconclusive.
- bm25 proposed minus removal_end (exposure10, n=28) -0.0214 [-0.0423, -0.0038], Holm p=1.0000, inconclusive.
- bm25 removal_end minus original (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 proposed minus original (mrr10, n=28) 0.0222 [-0.0073, 0.0654], Holm p=1.0000, inconclusive.
- bm25 proposed minus removal_pool (mrr10, n=28) 0.0170 [-0.0106, 0.0597], Holm p=1.0000, inconclusive.
- bm25 proposed minus fixed (mrr10, n=28) 0.0009 [-0.0090, 0.0128], Holm p=1.0000, inconclusive.
- bm25 proposed minus mean (mrr10, n=28) 0.0169 [-0.0125, 0.0605], Holm p=1.0000, inconclusive.
- bm25 proposed minus esens_rules (mrr10, n=28) 0.0182 [-0.0092, 0.0603], Holm p=1.0000, inconclusive.
- bm25 proposed minus removal_end (mrr10, n=28) 0.0170 [-0.0106, 0.0597], Holm p=1.0000, inconclusive.
- bm25 removal_end minus original (mrr10, n=28) 0.0052 [0.0000, 0.0141], Holm p=1.0000, inconclusive.
- e5 proposed minus original (exposure10, n=28) -0.0036 [-0.0154, 0.0077], Holm p=1.0000, inconclusive.
- e5 proposed minus removal_pool (exposure10, n=28) -0.0036 [-0.0154, 0.0077], Holm p=1.0000, inconclusive.
- e5 proposed minus fixed (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 proposed minus mean (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 proposed minus esens_rules (exposure10, n=28) -0.0036 [-0.0154, 0.0077], Holm p=1.0000, inconclusive.
- e5 proposed minus removal_end (exposure10, n=28) -0.0036 [-0.0154, 0.0077], Holm p=1.0000, inconclusive.
- e5 removal_end minus original (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 proposed minus original (mrr10, n=28) -0.0050 [-0.0253, 0.0133], Holm p=1.0000, inconclusive.
- e5 proposed minus removal_pool (mrr10, n=28) -0.0050 [-0.0253, 0.0133], Holm p=1.0000, inconclusive.
- e5 proposed minus fixed (mrr10, n=28) -0.0018 [-0.0071, 0.0023], Holm p=1.0000, inconclusive.
- e5 proposed minus mean (mrr10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 proposed minus esens_rules (mrr10, n=28) -0.0050 [-0.0253, 0.0133], Holm p=1.0000, inconclusive.
- e5 proposed minus removal_end (mrr10, n=28) -0.0050 [-0.0253, 0.0133], Holm p=1.0000, inconclusive.
- e5 removal_end minus original (mrr10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge proposed minus original (exposure10, n=28) -0.0036 [-0.0308, 0.0148], Holm p=1.0000, inconclusive.
- bge proposed minus removal_pool (exposure10, n=28) -0.0036 [-0.0308, 0.0148], Holm p=1.0000, inconclusive.
- bge proposed minus fixed (exposure10, n=28) 0.0036 [0.0000, 0.0115], Holm p=1.0000, inconclusive.
- bge proposed minus mean (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge proposed minus esens_rules (exposure10, n=28) 0.0036 [-0.0074, 0.0154], Holm p=1.0000, inconclusive.
- bge proposed minus removal_end (exposure10, n=28) -0.0036 [-0.0308, 0.0148], Holm p=1.0000, inconclusive.
- bge removal_end minus original (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge proposed minus original (mrr10, n=28) -0.0119 [-0.0296, 0.0000], Holm p=1.0000, inconclusive.
- bge proposed minus removal_pool (mrr10, n=28) -0.0077 [-0.0222, 0.0000], Holm p=1.0000, inconclusive.
- bge proposed minus fixed (mrr10, n=28) 0.0042 [0.0000, 0.0113], Holm p=1.0000, inconclusive.
- bge proposed minus mean (mrr10, n=28) -0.0040 [-0.0123, 0.0000], Holm p=1.0000, inconclusive.
- bge proposed minus esens_rules (mrr10, n=28) -0.0089 [-0.0259, 0.0000], Holm p=1.0000, inconclusive.
- bge proposed minus removal_end (mrr10, n=28) -0.0077 [-0.0222, 0.0000], Holm p=1.0000, inconclusive.
- bge removal_end minus original (mrr10, n=28) -0.0042 [-0.0113, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus original (exposure10, n=28) -0.0429 [-0.0714, -0.0179], Holm p=0.6551, inconclusive.
- hybrid proposed minus removal_pool (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus fixed (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus mean (exposure10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus esens_rules (exposure10, n=28) -0.0393 [-0.0655, -0.0172], Holm p=0.6551, inconclusive.
- hybrid proposed minus removal_end (exposure10, n=28) -0.0429 [-0.0741, -0.0172], Holm p=0.6551, inconclusive.
- hybrid removal_end minus original (exposure10, n=28) -0.0000 [-0.0107, 0.0107], Holm p=1.0000, inconclusive.
- hybrid proposed minus original (mrr10, n=28) -0.0625 [-0.1472, -0.0064], Holm p=1.0000, inconclusive.
- hybrid proposed minus removal_pool (mrr10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus fixed (mrr10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus mean (mrr10, n=28) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid proposed minus esens_rules (mrr10, n=28) -0.0610 [-0.1442, -0.0048], Holm p=1.0000, inconclusive.
- hybrid proposed minus removal_end (mrr10, n=28) -0.0699 [-0.1543, -0.0119], Holm p=1.0000, inconclusive.
- hybrid removal_end minus original (mrr10, n=28) 0.0074 [0.0000, 0.0187], Holm p=1.0000, inconclusive.

## 8. Does reactivation restore relevant results?

The prior exclusions detected in the original review were factual comparisons. No verified return to a rejected intent was found. Ordinary returns cannot establish recovery efficacy.

bm25 flagged 0 earlier exclusions, 0 return candidates and 0 verified returns.

e5 flagged 0 earlier exclusions, 0 return candidates and 0 verified returns.

bge flagged 0 earlier exclusions, 0 return candidates and 0 verified returns.

hybrid flagged 0 earlier exclusions, 0 return candidates and 0 verified returns.

|System|Group|Condition|N|MRR@10|Exposure@10|Recall@100|
|---|---|---|---:|---:|---:|---:|
|bm25|pooled|aware|46|0.0758|0.2526|0.5217|
|bm25|pooled|original|46|0.0758|0.2526|0.5217|
|bm25|pooled|persistent|46|0.0758|0.2526|0.5217|
|e5|pooled|aware|46|0.1323|0.1053|0.5109|
|e5|pooled|original|46|0.1323|0.1053|0.5109|
|e5|pooled|persistent|46|0.1323|0.1053|0.5109|
|bge|pooled|aware|46|0.1121|0.1211|0.5543|
|bge|pooled|original|46|0.1121|0.1211|0.5543|
|bge|pooled|persistent|46|0.1121|0.1211|0.5543|
|hybrid|pooled|aware|46|0.1341|0.1737|0.5978|
|hybrid|pooled|original|46|0.1341|0.1737|0.5978|
|hybrid|pooled|persistent|46|0.1341|0.1737|0.5978|

- bm25 aware minus persistent (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 aware minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 persistent minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 aware minus persistent (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 aware minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bm25 persistent minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus persistent (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 persistent minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus persistent (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 aware minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- e5 persistent minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus persistent (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge persistent minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus persistent (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge aware minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- bge persistent minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid aware minus persistent (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid aware minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid persistent minus original (exposure10, n=19) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid aware minus persistent (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid aware minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.
- hybrid persistent minus original (mrr10, n=46) 0.0000 [0.0000, 0.0000], Holm p=1.0000, inconclusive.