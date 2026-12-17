# Stop the MedTech PostgreSQL server (D:\pgdata\medtech only). "fast" = roll back open transactions, then stop cleanly.
. "$PSScriptRoot\_db_common.ps1"
& $PgCtl -D $PgData status *> $null
if ($LASTEXITCODE -ne 0) { Write-Host "Not running."; exit 0 }
& $PgCtl -D $PgData -m fast -w stop
