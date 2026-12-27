# Execution record

Windows 11 workspace, Python 3.11.12 in .venv, torch 2.7.1+cu118, GTX 1650. All pinned requirements are installed. Ten unit tests passed. A separate small integration run exercised BM25, E5, BGE and Hybrid, including FAISS serialization, vector reconstruction and reranking. The Windows builds of PyTorch and FAISS load incompatible OpenMP libraries in the same process. FAISS runs in a dedicated CPU subprocess using the same interpreter. No duplicate-library override is needed.

All six source files passed SHA-256 and integrity checks. There were 1,790 train, 1,783 dev and 4,429 test rows and 670,821 documents. Of the test questions, 3,147 had nonempty stale annotations. Empty lists are unassessed. The three complete BM25 indexes were built. Both the stratified sample and the full BM25 run finished. The audit recomputed metrics and checked 517 sample rankings and 21,678 full rankings, counting reused architecture files once.

## Full BM25 findings

These are exploratory. A first pass revealed clause spillover, also observed in development histories. A stricter scope check was frozen before this rerun. No test judgments informed the scoring rule or lambda. A separate process for FAISS was added after the BM25 rerun, leaving the BM25 algorithm and frozen extraction unchanged. Both protocol manifests are retained locally.

- The parser retained 448 of 1,239 Corrections (36.2%). This is a selected subset. The 446 length-matched controls showed an inconclusive explicit-minus-neutral difference of +0.0022 in exposure at 10.
- Explicit rejection increased exposure at 10 by 0.0480 without history (95% cluster interval 0.0419 to 0.0547). With history the difference was 0.0016 (−0.0009 to 0.0041). History amplification was −0.0464 (−0.0535 to −0.0397). These data suggest attenuation of the gap, even though absolute exposure with history can be high.
- All four synthetic histories were available for 318 questions. The three-minus-zero exposure difference was +0.0028 (−0.0013 to 0.0071). Spearman rho was 0.0047.
- Of 300 Follow-ups, 37 yielded pairs. Six had provisionally reviewed topic alignment and showed no mean exposure change. Most corrections were immediately before the final turn. No turn-by-turn persistence claim follows.
- Unmodified Correction, Self-repair and Value revision MRR at 10 were 0.1240, 0.1983 and 0.0620, respectively. Corresponding stale exposure was 0.1403, 0.0564 and 0.0658. These groups differ in composition.
- Original BM25, the history-aware method and fixed penalty had exposure at 10 of 0.1403, 0.1221 and 0.1121 on 1,239 Corrections including fallback. Their MRR at 10 was 0.1240, 0.1316 and 0.1304. The fixed penalty suppressed more stale material. The history-aware MRR advantage over fixed was inconclusive.
- The 2,048 ordinary returns included six flagged prior exclusions. Review found factual comparisons and no verified reactivation cases. Recovery efficacy is unidentifiable here.
- Architecture sensitivity remains pending dense results. Holm-adjusted significance in the generated reports is recalculated when systems are added.

## Long run

At handoff the complete study was launched with output redirected to .cache/study.log. Its first 1,024 E5 passages on OR-QuAC took about 50 seconds including startup. The peak PyTorch allocation was about 262 MiB, excluding driver and other processes. Total time depends strongly on passage lengths. Dense encoding of both corpora sets requires 1,341,642 passage encodings. Full-corpus dense results are pending. Check the live log and per-source progress files. The PowerShell log can label a tokenizer performance warning as NativeCommandError even when the next checkpoints succeed.

```powershell
Set-Location E:\safe-search-ecir-2027
Get-Content .cache/study.log -Tail 12
Get-ChildItem indexes/*/*/progress.json | ForEach-Object { Write-Output $_.FullName; Get-Content $_.FullName }
```

If the worker has stopped, resume with the single command below. Avoid concurrent writers.

```powershell
.\.venv\Scripts\python.exe -u -m research.study
```

After all systems finish, verify with the commands below.

```powershell
.\.venv\Scripts\python.exe -m research.check_runs sample
.\.venv\Scripts\python.exe -m research.check_runs full
```

## Paused by request, 25 December 2026

The study is stopped. The E5 OR-QuAC checkpoint contains 3,072 of 73,992 passages. Resume only when requested. The next passage is 3,073.

## Resumed 25 December 2026

Verified 3,072 existing vectors and unchanged protocol. Resumed research.study and confirmed a new E5 OR-QuAC checkpoint at 4096 passages. See .cache/study.log for ongoing progress.


## Paused 26 December 2026

Study stopped by request. Verified 64,512 normalized BGE TopiOCQA embeddings of 434,179 and unchanged protocol. Next passage 64,513. Resume only when requested with `.\.venv\Scripts\python.exe -u -m research.study` from the project root.
Resumed BGE TopiOCQA from 64,512 verified embeddings. Confirmed progress to 66560 on 26 December 2026. Monitor indexes/topiocqa/bge/progress.json directly as the appended study log uses a different encoding from the earlier run.
