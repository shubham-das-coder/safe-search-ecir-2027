param([string]$Config = "configs/gpu.yaml")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
foreach ($cmd in 'doctor','prepare','validate','analyze-data','build-index','smoke','pilot') {
    if ($cmd -eq 'smoke') {
        .\.venv\Scripts\python.exe -m pytest -q
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
    }
    $flags = @()
    if ($cmd -in "smoke","pilot") { $flags += "--counterfactual" }
    .\.venv\Scripts\python.exe -m src.main $cmd --config $Config @flags
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
