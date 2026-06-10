$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"

Set-Location $Backend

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
  throw "Failed to install backend dependencies."
}

Write-Host "Backend environment is ready in $Backend\.venv"
