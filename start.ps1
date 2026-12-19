# InfraMind AI - Start Backend and Streamlit Frontend
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Virtual environment not found. Run .\setup.ps1 first."
    exit 1
}

# Read BACKEND_PORT / FRONTEND_PORT from .env if set (defaults: 8000 / 8501)
$BackendPort = 8000
$FrontendPort = 8501
$EnvFile = Join-Path $ProjectRoot ".env"
if (Test-Path $EnvFile) {
    foreach ($line in Get-Content $EnvFile) {
        if ($line -match "^BACKEND_PORT=(\d+)") { $BackendPort = [int]$Matches[1] }
        if ($line -match "^FRONTEND_PORT=(\d+)") { $FrontendPort = [int]$Matches[1] }
    }
}

$PortInUse = Get-NetTCPConnection -LocalPort $BackendPort -State Listen -ErrorAction SilentlyContinue
if ($PortInUse) {
    Write-Warning "Port $BackendPort is already in use (e.g., by Docker Desktop). Stop the conflicting service or set BACKEND_PORT=8001 and API_BASE_URL=http://127.0.0.1:8001 in .env."
    exit 1
}

$PidDir = Join-Path $ProjectRoot "data"
New-Item -ItemType Directory -Force -Path $PidDir | Out-Null

Write-Host "Starting InfraMind AI FastAPI Backend on http://127.0.0.1:$BackendPort ..." -ForegroundColor Cyan
$BackendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$BackendPort" `
    -WorkingDirectory $ProjectRoot `
    -PassThru

Write-Host "Starting InfraMind AI Streamlit Dashboard on http://localhost:$FrontendPort ..." -ForegroundColor Cyan
$FrontendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "streamlit", "run", "frontend/app.py", "--server.port", "$FrontendPort", "--server.address", "127.0.0.1", "--server.headless", "true" `
    -WorkingDirectory $ProjectRoot `
    -PassThru

@($BackendProc.Id, $FrontendProc.Id) | Set-Content -Path (Join-Path $PidDir "inframind.pids")

Write-Host ""
Write-Host "InfraMind AI is running!" -ForegroundColor Green
Write-Host "  Frontend : http://localhost:$FrontendPort"
Write-Host "  Backend  : http://127.0.0.1:$BackendPort"
Write-Host "  Swagger  : http://127.0.0.1:$BackendPort/docs"
Write-Host "  Health   : http://127.0.0.1:$BackendPort/health"
Write-Host "Run .\stop.ps1 to stop both services."
