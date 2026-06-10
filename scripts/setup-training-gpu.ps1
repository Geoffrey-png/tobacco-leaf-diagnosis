$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Training = Join-Path $Root "training"
$VenvPython = Join-Path $Training ".venv\Scripts\python.exe"
$CacheDir = Join-Path $Training ".pip-cache"

Set-Location $Training

if (-not (Test-Path $VenvPython)) {
  py -3.12 --version *> $null
  if ($LASTEXITCODE -eq 0) {
    py -3.12 -m venv .venv
  } else {
    python -m venv .venv
  }
}

& $VenvPython -m pip install --upgrade pip --cache-dir $CacheDir
if ($LASTEXITCODE -ne 0) {
  throw "Failed to upgrade pip."
}

& $VenvPython -m pip install `
  torch==2.6.0 `
  torchvision==0.21.0 `
  torchaudio==2.6.0 `
  --index-url https://download.pytorch.org/whl/cu124 `
  --cache-dir $CacheDir
if ($LASTEXITCODE -ne 0) {
  throw "Failed to install CUDA PyTorch dependencies."
}

& $VenvPython -m pip install -r requirements.txt --cache-dir $CacheDir
if ($LASTEXITCODE -ne 0) {
  throw "Failed to install training dependencies."
}

& $VenvPython -m pip install --force-reinstall `
  numpy `
  Pillow `
  opencv-python `
  opencv-python-headless `
  scipy `
  matplotlib `
  --cache-dir $CacheDir
if ($LASTEXITCODE -ne 0) {
  throw "Failed to repair binary packages for the active Python version."
}

Set-Location $Root
& $VenvPython training\check_training_env.py
if ($LASTEXITCODE -ne 0) {
  throw "Training environment check failed."
}

Write-Host "GPU training environment is ready in $Training\.venv"
