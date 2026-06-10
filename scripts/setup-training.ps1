$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Training = Join-Path $Root "training"
$VenvPython = Join-Path $Training ".venv\Scripts\python.exe"

Set-Location $Training

if (-not (Test-Path $VenvPython)) {
  py -3.12 --version *> $null
  if ($LASTEXITCODE -eq 0) {
    py -3.12 -m venv .venv
  } else {
    python -m venv .venv
  }
}

& $VenvPython -m pip install -r requirements.txt --cache-dir .pip-cache
if ($LASTEXITCODE -ne 0) {
  throw "Failed to install training dependencies."
}

Write-Host "Training environment is ready in $Training\.venv"
