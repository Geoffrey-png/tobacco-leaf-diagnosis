$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Training = Join-Path $Root "training"
$VenvPython = Join-Path $Training ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
  throw "Training virtual environment is missing. Run .\scripts\setup-training-gpu.ps1 first."
}

Set-Location $Root
& $VenvPython training\check_training_env.py --require-cuda
if ($LASTEXITCODE -ne 0) {
  throw "CUDA training environment is not ready."
}

& $VenvPython training\train_yolo.py `
  --model yolo11n.pt `
  --data training\dataset.clean.yaml `
  --epochs 2 `
  --batch 4 `
  --imgsz 640 `
  --device 0 `
  --patience 2 `
  --project runs `
  --name tobacco_clean_v1_smoke `
  --exist-ok
if ($LASTEXITCODE -ne 0) {
  throw "YOLO smoke training failed."
}
