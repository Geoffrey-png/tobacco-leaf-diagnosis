$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
  throw "Backend virtual environment is missing. Run .\scripts\setup-backend.ps1 first."
}

Set-Location $Backend
& $VenvPython -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
