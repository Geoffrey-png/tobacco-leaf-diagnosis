param(
  [switch]$RequireCuda
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Training = Join-Path $Root "training"
$VenvPython = Join-Path $Training ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
  throw "Training virtual environment is missing. Run .\scripts\setup-training.ps1 first."
}

Set-Location $Root
$argsList = @("training\check_training_env.py")
if ($RequireCuda) {
  $argsList += "--require-cuda"
}

& $VenvPython @argsList
if ($LASTEXITCODE -ne 0) {
  throw "Training environment check failed."
}
