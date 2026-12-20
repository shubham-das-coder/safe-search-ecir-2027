param([switch]$Full)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            py -3.12 -m venv .venv
        } else {
            python -m venv .venv
        }
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    .\.venv\Scripts\python.exe -m pytest -q
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    .\.venv\Scripts\python.exe main.py run --version sample
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if ($Full) {
        .\.venv\Scripts\python.exe main.py run --version full
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
} finally {
    Pop-Location
}
