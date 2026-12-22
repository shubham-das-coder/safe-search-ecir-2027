param([ValidateSet("cu126","cu128")][string]$Cuda="cu128", [string]$Config="configs/gpu.yaml")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path .\.venv\Scripts\python.exe)) {
    python -m venv .venv
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
$torchOptions = @("torch==2.8.0+$Cuda","--extra-index-url","https://download.pytorch.org/whl/$Cuda")
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt @torchOptions
if ($LASTEXITCODE) { exit $LASTEXITCODE }
.\.venv\Scripts\python.exe -m pip check
if ($LASTEXITCODE) { exit $LASTEXITCODE }
.\.venv\Scripts\python.exe -m src.main doctor --config $Config
exit $LASTEXITCODE
