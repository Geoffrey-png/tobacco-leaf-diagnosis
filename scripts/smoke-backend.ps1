$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"
$SmokeDir = Join-Path $Backend ".smoke"
$SmokeImage = Join-Path $SmokeDir "smoke.png"
$Port = 8010

if (-not (Test-Path $VenvPython)) {
  throw "Backend virtual environment is missing. Run .\scripts\setup-backend.ps1 first."
}

New-Item -ItemType Directory -Force -Path $SmokeDir | Out-Null

$pngBase64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
[IO.File]::WriteAllBytes($SmokeImage, [Convert]::FromBase64String($pngBase64))

$job = Start-Job -ScriptBlock {
  param($backend, $python, $port)
  Set-Location -LiteralPath $backend
  & $python -m uvicorn app.main:app --host 127.0.0.1 --port $port
} -ArgumentList $Backend, $VenvPython, $Port

try {
  $ready = $false
  for ($i = 0; $i -lt 30; $i++) {
    try {
      $health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/health" -Method Get
      if ($health.status -eq "ok") {
        $ready = $true
        break
      }
    } catch {
      Start-Sleep -Milliseconds 500
    }
  }

  if (-not $ready) {
    Receive-Job $job -Keep | Write-Host
    throw "Backend server did not become ready."
  }

  $model = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/model/info" -Method Get
  if ($model.status -ne "not_loaded") {
    throw "Unexpected model status: $($model.status)"
  }

  $curl = Get-Command curl.exe -ErrorAction Stop
  $uploadJson = & $curl.Source -s -X POST `
    -F "file=@$SmokeImage;type=image/png" `
    "http://127.0.0.1:$Port/api/detect"

  $upload = $uploadJson | ConvertFrom-Json
  if ($upload.result_code -ne "model_not_ready") {
    throw "Unexpected detection result code: $($upload.result_code)"
  }

  $list = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/detections" -Method Get
  if ($list.total -lt 1) {
    throw "Detection history was not written."
  }

  Write-Host "Backend smoke test passed."
} finally {
  Stop-Job $job -ErrorAction SilentlyContinue
  Remove-Job $job -Force -ErrorAction SilentlyContinue
}
