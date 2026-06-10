param(
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$ScriptArgs
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Training = Join-Path $Root "training"
$VenvPython = Join-Path $Training ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
  throw "Training virtual environment is missing. Run .\scripts\setup-training.ps1 first."
}

Set-Location $Root
& $VenvPython training\export_best_model.py @ScriptArgs
if ($LASTEXITCODE -ne 0) {
  throw "Best model export command failed."
}
