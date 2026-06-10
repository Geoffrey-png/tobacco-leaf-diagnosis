$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Frontend = Join-Path $Root "frontend"

if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
  throw "Frontend dependencies are missing. Run .\scripts\setup-frontend.ps1 first."
}

Set-Location $Frontend
npm run dev
