# Show whether the MedTech PostgreSQL server is running, and prove which data folder answers on port 5433.
. "$PSScriptRoot\_db_common.ps1"
& $PgCtl -D $PgData status
$running = ($LASTEXITCODE -eq 0)
& $PgIsReady -h localhost -p $PgPort
if ($running) {
    $pidLine = (Get-Content -LiteralPath (Join-Path $PgData "postmaster.pid") -TotalCount 1).Trim()
    $listen = Get-NetTCPConnection -LocalPort $PgPort -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listen -and "$($listen.OwningProcess)" -eq $pidLine) {
        Write-Host "Port $PgPort is served by PID $pidLine, which runs on $PgData."
    } else {
        Write-Host "WARNING: port $PgPort is not owned by this cluster (owner PID: $($listen.OwningProcess), cluster PID: $pidLine)."
    }
}
Write-Host "Log file: $PgLog"
