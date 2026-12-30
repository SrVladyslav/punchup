#!/bin/sh
# Replace the database with a backup. Everything currently in it is lost.
# Works on Linux and on Windows (Git Bash).
#   sh scripts/db-restore.sh backups/punchup-XXXX.dump
set -e

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <path to .dump>" >&2
    exit 1
fi
if [ ! -f "$1" ]; then
    echo "No such file: $1" >&2
    exit 1
fi
# A custom-format dump starts with "PGDMP". Check before stopping anything.
if [ "$(head -c 5 "$1")" != "PGDMP" ]; then
    echo "Not a backup made by db-backup: $1" >&2
    exit 1
fi

# Resolve the path before changing folder, so relative paths keep working.
file="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
cd "$(dirname "$0")/.."

docker compose up -d --wait postgres
docker compose stop backend
docker compose exec -T postgres pg_restore -U admin -d punchup \
    --no-owner --clean --if-exists --single-transaction <"$file"
docker compose up -d

echo "Restored $file"
