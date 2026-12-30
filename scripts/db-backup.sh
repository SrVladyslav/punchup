#!/bin/sh
# Copy the database out of the container into backups/ on this PC.
# Works on Linux and on Windows (Git Bash).
#   sh scripts/db-backup.sh
set -e

cd "$(dirname "$0")/.."

mkdir -p backups
file="backups/punchup-$(date +%Y%m%d-%H%M%S).dump"

# Write to a temporary name, so a failed dump never looks like a backup.
trap 'rm -f "$file.part"' EXIT

docker compose up -d --wait postgres
# Streamed through stdout: no paths inside the container, which Git Bash would rewrite.
docker compose exec -T postgres pg_dump -U admin -d punchup --format=custom >"$file.part"
mv "$file.part" "$file"

echo "Backup written to $file"
