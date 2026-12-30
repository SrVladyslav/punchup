#!/bin/sh
# ^ "Shebang": tells the OS to run this file with sh (the POSIX shell).

# Usage: ./scripts/test.sh [pytest options]
#   e.g. ./scripts/test.sh -k load
# Lints and tests the backend and the frontend.

# Stop the whole script as soon as any command fails (exits non-zero).
set -e

# ---------------------------------------------------------------------------
# Colors
# ---------------------------------------------------------------------------
# ANSI escape codes: 32 = green, 31 = red, 1 = bold, 0 = reset.
# [ -t 1 ] is true when stdout is a terminal. When output is redirected to a
# file, we skip colors so the file stays clean.
if [ -t 1 ]; then
    GREEN=$(printf '\033[32m')
    RED=$(printf '\033[31m')
    BOLD=$(printf '\033[1m')
    RESET=$(printf '\033[0m')
else
    GREEN=; RED=; BOLD=; RESET=
fi

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
# ok "text"   -> prints a green check mark followed by the text.
ok() { printf '%s✔%s %s\n' "$GREEN" "$RESET" "$1"; }

# fail "text" -> prints a red cross followed by the text, to stderr.
fail() { printf '%s✘%s %s\n' "$RED" "$RESET" "$1" >&2; }

# title "text" -> prints an empty line and a bold heading.
title() { printf '\n%s%s%s\n' "$BOLD" "$1" "$RESET"; }

# check "label" command arg1 arg2 ...
# Runs the command with its output visible, then prints ✔ or ✘.
check() {
    label=$1
    shift
    if "$@"; then
        ok "$label"
    else
        fail "$label"
        exit 1
    fi
}

# ---------------------------------------------------------------------------
# Do the work
# ---------------------------------------------------------------------------
# Move to the project root (the parent of this script's folder), so the
# script works no matter which folder you run it from.
cd "$(dirname "$0")/.."

# First, because it is quick: a .env file must never reach git.
title "Secrets"
check ".env stays out of git" sh scripts/check-env.sh

# The backend tests need PostgreSQL. --wait blocks until it is healthy.
title "Database"
check "PostgreSQL is up" docker compose up -d --wait postgres

# "ruff check --fix" repairs what it can; "ruff format --check" only reports
# files that need formatting (fix them with "uv run ruff format .").
title "Backend: lint and format"
cd backend
check "Ruff lint" uv run ruff check --fix .
check "Ruff format" uv run ruff format --check .

# No spinner here: we want to see pytest's output while it runs.
# "$@" passes any extra arguments of this script on to pytest.
title "Backend: tests"
check "Backend tests" uv run pytest -v "$@"

# "npm run lint" only reports; fix with "npm run lint:fix".
title "Frontend: lint, types and tests"
cd ../frontend
if [ ! -d node_modules ]; then
    check "Install dependencies" npm ci
fi
check "Biome lint and format" npm run --silent lint
check "Type check" npm run --silent typecheck
check "Frontend tests" npm run --silent test

printf '\n'
ok "Everything passed"
