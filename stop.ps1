# InfraMind AI - Stop Backend and Frontend services
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $ProjectRoot "data\inframind.pids"

if (Test-Path $PidFile) {
    $Pids = Get-Content $PidFile
    foreach ($ProcessId in $Pids) {
        if ($ProcessId -match "^\d+$") {
            Stop-Process -Id ([int]$ProcessId) -Force -ErrorAction SilentlyContinue
        }
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    Write-Host "Stopped InfraMind AI processes." -ForegroundColor Green
} else {
    Write-Host "No PID file found at data\inframind.pids." -ForegroundColor Yellow
}
