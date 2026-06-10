$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Training = Join-Path $Root "training"
$VenvPython = Join-Path $Training ".venv\Scripts\python.exe"
$SmokeWeights = Join-Path $Root "runs\tobacco_clean_v1_smoke\weights\best.pt"

if (-not (Test-Path $VenvPython)) {
  throw "Training virtual environment is missing. Run .\scripts\setup-training-gpu.ps1 first."
}

if (-not (Test-Path $SmokeWeights)) {
  throw "Smoke best.pt is missing. Run .\scripts\train-yolo-smoke.ps1 first."
}

Set-Location $Root
& $VenvPython training\check_training_env.py --require-cuda
if ($LASTEXITCODE -ne 0) {
  throw "CUDA training environment is not ready."
}

& $VenvPython training\evaluate_yolo.py `
  --weights runs\tobacco_clean_v1_smoke\weights\best.pt `
  --data training\dataset.clean.yaml `
  --batch 4 `
  --imgsz 640 `
  --device 0 `
  --split val `
  --project runs `
  --name tobacco_clean_v1_smoke_eval
if ($LASTEXITCODE -ne 0) {
  throw "YOLO smoke evaluation failed."
}
