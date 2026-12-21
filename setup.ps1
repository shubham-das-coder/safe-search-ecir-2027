param([switch]$CpuOnly)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path .\.venv\Scripts\python.exe)) {
    python -m venv .venv
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
$torchOptions = @()
if (!$CpuOnly -and (Get-Command nvidia-smi -ErrorAction SilentlyContinue)) {
    $gpu = nvidia-smi --query-gpu=compute_cap,driver_version --format=csv,noheader,nounits | Select-Object -First 1
    if ($gpu -match '^(\d+)\.\d+,\s*(\d+)\.' -and [int]$Matches[1] -ge 7 -and [int]$Matches[1] -lt 10 -and [int]$Matches[2] -ge 560) {
        $torchOptions = @("torch==2.8.0+cu126","--extra-index-url","https://download.pytorch.org/whl/cu126")
    }
}
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt @torchOptions
if ($LASTEXITCODE) { exit $LASTEXITCODE }
.\.venv\Scripts\python.exe -m pip check
if ($LASTEXITCODE) { exit $LASTEXITCODE }
.\.venv\Scripts\python.exe -m src.main doctor
exit $LASTEXITCODE
