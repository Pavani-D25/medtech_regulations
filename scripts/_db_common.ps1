# Shared settings for db_start / db_stop / db_status.
# These scripts act ONLY on the MedTech cluster below. They never touch any other data folder.
$ErrorActionPreference = "Stop"
$PgBin   = "D:\pgsql\Library\bin"
$PgData  = "D:\pgdata\medtech"
$PgLog   = "D:\pgdata\medtech_logs\postgres.log"
$PgPort  = 5433

if ((Resolve-Path -LiteralPath $PgData).Path.TrimEnd('\') -ne "D:\pgdata\medtech") {
    throw "Refusing to run: data folder is not D:\pgdata\medtech"
}
if (-not (Test-Path -LiteralPath (Join-Path $PgData "PG_VERSION"))) {
    throw "$PgData is not a PostgreSQL data folder"
}
$PgCtl     = Join-Path $PgBin "pg_ctl.exe"
$PgIsReady = Join-Path $PgBin "pg_isready.exe"
