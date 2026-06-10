param(
  [switch]$SkipAugment,
  [switch]$SkipFinetune,
  [switch]$CompareOnly,
  [int]$AugPerImage = 3,
  [int]$FinetuneEpochs = 30
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Training = Join-Path $Root "training"
$VenvPython = Join-Path $Training ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
  throw "Training virtual environment is missing. Run .\scripts\setup-training.ps1 first."
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  模型诊断与优化全流程" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

$StartTime = Get-Date

# =========================================================
#  Step 1: 模型诊断
# =========================================================
Write-Host "[1/5] 模型诊断 — 全面评估与逐类分析 ..." -ForegroundColor Cyan
& $VenvPython "$Training\diagnose_model.py"
if ($LASTEXITCODE -ne 0) { throw "Diagnosis failed." }
Write-Host ""

# =========================================================
#  Step 2: 错误分析
# =========================================================
Write-Host "[2/5] 错误分析 — FP/FN 聚类 ..." -ForegroundColor Cyan
& $VenvPython "$Training\error_analysis.py" --split test
if ($LASTEXITCODE -ne 0) { throw "Error analysis failed." }
Write-Host ""

# =========================================================
#  Step 3: 定向增强 (可选跳过)
# =========================================================
if (-not $SkipAugment) {
  Write-Host "[3/5] 定向数据增强 — 薄弱类别针对性增强 ..." -ForegroundColor Cyan
  & $VenvPython "$Training\data_augmentation.py" --aug-per-image $AugPerImage
  if ($LASTEXITCODE -ne 0) { throw "Data augmentation failed." }
} else {
  Write-Host "[3/5] 数据增强已跳过 (--SkipAugment)" -ForegroundColor Yellow
}
Write-Host ""

# =========================================================
#  Step 4: 微调训练 (可选跳过)
# =========================================================
if (-not $SkipFinetune) {
  Write-Host "[4/5] 微调训练 — 定向优化 ..." -ForegroundColor Cyan
  if ($CompareOnly) {
    & $VenvPython "$Training\fine_tune.py" --compare-only `
      --finetuned-weights "$Root\runs\tobacco_clean_v1_finetuned\weights\best.pt"
  } else {
    & $VenvPython "$Training\fine_tune.py" --epochs $FinetuneEpochs
  }
  if ($LASTEXITCODE -ne 0) { throw "Fine-tuning failed." }
} else {
  Write-Host "[4/5] 微调训练已跳过 (--SkipFinetune)" -ForegroundColor Yellow
}
Write-Host ""

# =========================================================
#  Step 5: 生成报告
# =========================================================
Write-Host "[5/5] 性能对比报告 — 可视化 ..." -ForegroundColor Cyan
& $VenvPython "$Training\generate_report.py"
if ($LASTEXITCODE -ne 0) { throw "Report generation failed." }
Write-Host ""

$Elapsed = (Get-Date) - $StartTime
Write-Host "========================================" -ForegroundColor Green
Write-Host "  全流程完成！ 耗时: $($Elapsed.TotalMinutes.ToString('0.0')) 分钟" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "  产出文件:" -ForegroundColor Yellow
Write-Host "    诊断报告:  runs\tobacco_clean_v1_diagnosis\diagnosis_report.json"
Write-Host "    错误分析:  runs\tobacco_clean_v1_diagnosis\error_analysis.json"
Write-Host "    逐类指标:  runs\tobacco_clean_v1_diagnosis\per_class_metrics.csv"
Write-Host "    对比报告:  runs\tobacco_clean_v1_diagnosis\comparison_report\diagnosis_report.html"
Write-Host "    可视图表:  runs\tobacco_clean_v1_diagnosis\comparison_report\*.png"
