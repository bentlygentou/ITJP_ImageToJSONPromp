# OMNIVISION launcher — Windows PowerShell
# Creates venv on first run, installs deps, starts FastAPI, opens browser.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$venv = Join-Path $root ".venv"
$py   = Join-Path $venv "Scripts\python.exe"
$pip  = Join-Path $venv "Scripts\pip.exe"
$marker = Join-Path $venv ".deps_ok"

if (-not (Test-Path $py)) {
  Write-Host "[OMNIVISION] Creating venv at .venv ..." -ForegroundColor Cyan
  python -m venv $venv
}

if (-not (Test-Path $marker)) {
  Write-Host "[OMNIVISION] Installing Python deps (this is a one-time step)..." -ForegroundColor Cyan
  & $py -m pip install --upgrade pip
  & $pip install -r (Join-Path $root "backend\requirements.txt")
  if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
  New-Item -ItemType File -Path $marker -Force | Out-Null
}

$port = 8766
# auto-fallback if 8766 is busy
try {
  $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Parse("127.0.0.1"), $port)
  $l.Start(); $l.Stop()
} catch {
  foreach ($p in 8767, 8800, 9000, 9100) {
    try {
      $l = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Parse("127.0.0.1"), $p)
      $l.Start(); $l.Stop(); $port = $p; break
    } catch {}
  }
}
Write-Host "[OMNIVISION] Starting FastAPI on http://localhost:$port ..." -ForegroundColor Green
Start-Process "http://localhost:$port"
& $py -m uvicorn app.main:app --app-dir (Join-Path $root "backend") --host 127.0.0.1 --port $port --log-level info
