$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Frontend = Join-Path $Root "frontend"

Set-Location $Frontend
npm install --cache .npm-cache

Write-Host "Frontend dependencies are ready in $Frontend\node_modules"
