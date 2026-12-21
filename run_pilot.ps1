param([string]$Config = "configs/base.yaml")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
foreach ($cmd in 'doctor','prepare','validate','analyze-data','build-index','smoke','pilot') {
    if ($cmd -eq 'smoke') {
        .\.venv\Scripts\python.exe -m pytest -q
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
    }
    .\.venv\Scripts\python.exe -m src.main $cmd --config $Config
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
