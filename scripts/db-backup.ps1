# Copy the database out of the container into backups/ on this PC.
#   powershell -ExecutionPolicy Bypass -File scripts\db-backup.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

function Invoke-Compose {
    docker compose @args
    if ($LASTEXITCODE -ne 0) { throw "docker compose $($args -join ' ') failed" }
}

New-Item -ItemType Directory -Force backups | Out-Null
$file = "backups\punchup-{0}.dump" -f (Get-Date -Format "yyyyMMdd-HHmmss")

Invoke-Compose up -d --wait postgres
# Dump to a file inside the container and copy it: PowerShell redirection would corrupt it.
Invoke-Compose exec -T postgres pg_dump -U admin -d punchup --format=custom --file=/tmp/punchup.dump
Invoke-Compose cp postgres:/tmp/punchup.dump $file
Invoke-Compose exec -T postgres rm /tmp/punchup.dump

Write-Host "Backup written to $file"
