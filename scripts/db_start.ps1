# Start the MedTech PostgreSQL server (D:\pgdata\medtech, port 5433, localhost only).
# It does not start by itself after a reboot, so run this first.
. "$PSScriptRoot\_db_common.ps1"
& $PgCtl -D $PgData status *> $null
if ($LASTEXITCODE -eq 0) { Write-Host "Already running (data folder $PgData, port $PgPort)."; exit 0 }
New-Item -ItemType Directory -Force (Split-Path $PgLog) | Out-Null
& $PgCtl -D $PgData -l $PgLog -w start
if ($LASTEXITCODE -ne 0) { Write-Host "Start failed - see $PgLog"; exit 1 }
& $PgIsReady -h localhost -p $PgPort
