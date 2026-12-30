# Replace the database with a backup. Everything currently in it is lost.
#   powershell -ExecutionPolicy Bypass -File scripts\db-restore.ps1 backups\punchup-XXXX.dump
param([Parameter(Mandatory)][string]$File)
$ErrorActionPreference = "Stop"
$path = (Resolve-Path $File).Path
Set-Location (Join-Path $PSScriptRoot "..")

function Invoke-Compose {
    docker compose @args
    if ($LASTEXITCODE -ne 0) { throw "docker compose $($args -join ' ') failed" }
}

Invoke-Compose up -d --wait postgres
Invoke-Compose stop backend
Invoke-Compose cp $path postgres:/tmp/restore.dump
Invoke-Compose exec -T postgres pg_restore -U admin -d punchup --no-owner --clean --if-exists --single-transaction /tmp/restore.dump
Invoke-Compose exec -T postgres rm /tmp/restore.dump
Invoke-Compose up -d
Write-Host "Restored $path"
