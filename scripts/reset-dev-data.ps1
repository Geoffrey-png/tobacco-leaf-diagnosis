$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$DbPath = Join-Path $Root "backend\app.db"
$Uploads = Join-Path $Root "uploads"
$Outputs = Join-Path $Root "outputs"

if (Test-Path $DbPath) {
  Remove-Item -LiteralPath $DbPath -Force
}

foreach ($dir in @($Uploads, $Outputs)) {
  if (-not (Test-Path $dir)) {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
  }

  Get-ChildItem -Force -LiteralPath $dir |
    Where-Object { $_.Name -ne ".gitkeep" } |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force }
}

Write-Host "Development data has been reset."
