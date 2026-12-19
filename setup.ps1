# InfraMind AI - Windows Setup Script (does not alter PowerShell execution policy)
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "=== InfraMind AI Setup ===" -ForegroundColor Cyan

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating Python virtual environment at .venv..." -ForegroundColor Yellow
    python -m venv (Join-Path $ProjectRoot ".venv")
}

Write-Host "Installing dependencies..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $ProjectRoot "requirements.txt")

$EnvFile = Join-Path $ProjectRoot ".env"
$EnvExample = Join-Path $ProjectRoot ".env.example"
if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "Created .env from .env.example. Add GROQ_API_KEY and HINDSIGHT_API_KEY privately in .env." -ForegroundColor Green
}

Write-Host "Initializing SQLite database..." -ForegroundColor Yellow
& $VenvPython -c "from backend.database import init_db; init_db(); print('Database initialized.')"

Write-Host "Setup complete! Run .\start.ps1 to launch Backend + Frontend." -ForegroundColor Green
