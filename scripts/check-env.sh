#!/bin/sh
# Checks that no .env file can reach a commit or a push. test.sh runs it.
#
# Usage: sh scripts/check-env.sh
#
# It fails when:
#   * .gitignore no longer ignores .env;
#   * a .env file is tracked, staged, or would be picked up by "git add .";
#   * a commit that was never pushed holds a .env file or an Anthropic key.

set -eu

cd "$(dirname "$0")/.."

# --no-index: ask about the rules only, even if .env is tracked or does not exist.
if ! git check-ignore -q --no-index .env; then
    echo ".gitignore does not ignore .env. Add it back."
    exit 1
fi

tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT

# Tracked files plus new files that are not ignored: what "git add ." would commit.
git ls-files -z --cached --others --exclude-standard >"$tmp"
bad=$(tr '\000' '\n' <"$tmp" |
    sed -e 's#^\.env\.example$##' -e 's#/\.env\.example$#/#' |
    LC_ALL=C grep -iE '(^|/)([^/]*\.env|\.env\.[^/]*|\.envrc)(/|$)' || true)

if [ -n "$bad" ]; then
    echo "These .env files would be committed:"
    printf '%s\n' "$bad" | sed 's/^/  /'
    echo "Add them to .gitignore. If already tracked: git rm --cached <file>"
    exit 1
fi

# Older commits that are still waiting to be pushed.
sh scripts/check-secrets.sh HEAD
