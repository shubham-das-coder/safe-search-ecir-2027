param(
    [ValidateSet('Setup','Data','Corpora','Test','Preview','Evaluate','Study','StudyPreview')]
    [string]$Stage='Test',
    [ValidateSet('topiocqa','qrecc','both')][string]$Dataset='both',
    [ValidateSet('bm25','e5small','e5base','rrf','all')][string]$Model='bm25',
    [switch]$RetrievalOnly,
    [ValidateRange(0,2147483647)][int]$Limit=0,
    [ValidateRange(-1,1)][double]$Threshold=0.80
)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    function Invoke-ProjectPython {
        # Windows PowerShell treats redirected native stderr (including tqdm)
        # as errors. Let the interpreter's exit status decide success.
        $ErrorActionPreference = 'Continue'
        & $python @args
        if ($LASTEXITCODE -ne 0) { throw "Python exited with $LASTEXITCODE" }
    }
    if ($Stage -eq 'Setup') {
        if (!(Test-Path -LiteralPath $python)) { py -3.12 -m venv .venv }
        Invoke-ProjectPython -m pip install -r requirements.txt
        Invoke-ProjectPython fetch.py intfloat/e5-small-v2 intfloat/e5-base-v2 Qwen/Qwen2.5-0.5B-Instruct
    } elseif ($Stage -eq 'Data') {
        Invoke-ProjectPython fetch.py topiocqa_train.jsonl topiocqa_valid.jsonl qrecc-training.json qrecc-test.json
        Invoke-ProjectPython prepare.py
    } elseif ($Stage -eq 'Test') {
        Invoke-ProjectPython -m pytest -q
        Invoke-ProjectPython prepare.py audit
    } elseif ($Stage -in 'Study','StudyPreview') {
        $options = @('study.py','--dataset',$Dataset,'--model',$Model,'--threshold',
                     $Threshold.ToString([cultureinfo]::InvariantCulture))
        if ($Stage -eq 'StudyPreview') { $options += '--preview' }
        if ($RetrievalOnly) { $options += '--retrieval-only' }
        if ($Limit -gt 0) { $options += @('--limit',"$Limit") }
        Invoke-ProjectPython @options
    } else {
        if ($Model -eq 'all') { throw 'Use -Stage Study or StudyPreview with -Model all' }
        $sets = if ($Dataset -eq 'both') { @('topiocqa','qrecc') } else { @($Dataset) }
        foreach ($ds in $sets) {
            if ($Stage -eq 'Corpora') {
                if (Test-Path -LiteralPath "datasets/$ds/passages.jsonl") { continue }
                $archive = if ($ds -eq 'topiocqa') { 'full_wiki_segments.tsv' } else { 'passages.zip' }
                Invoke-ProjectPython fetch.py $archive
                Invoke-ProjectPython prepare.py "$ds-corpus"
            } else {
                $options = @('rag.py',$ds,'--model',$Model,'--threshold',
                             $Threshold.ToString([cultureinfo]::InvariantCulture))
                if ($Stage -eq 'Preview') {
                    if ($ds -eq 'qrecc' -and !(Test-Path 'datasets/qrecc/passages_preview.jsonl')) { Invoke-ProjectPython prepare.py preview }
                    $qid = if ($ds -eq 'topiocqa') { 'topiocqa:validation:4:2' } else { 'qrecc:test:14:3' }
                    $options += @('--preview','--qid',$qid,'--top-k','2')
                }
                if ($RetrievalOnly) { $options += '--retrieval-only' }
                if ($Limit -gt 0) { $options += @('--limit',"$Limit") }
                Invoke-ProjectPython @options
            }
        }
    }
} finally { Pop-Location }
