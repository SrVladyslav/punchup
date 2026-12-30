#!/bin/sh
# Refuses a push that would send a .env file or an Anthropic key.
#
# Usage: sh scripts/check-secrets.sh [commit]     (default: HEAD)
#
# It checks everything "git push origin <commit>" would send: every commit
# that origin does not have yet, not only the latest one. A secret added in one
# commit and deleted in the next is still sent, so it is still refused.
#
# Exit code 0 = safe to push. Anything else = do not push, also when the check
# itself fails. Only file names and commit ids are printed, never a key.

set -eu

commit=${1:-HEAD}

# An Anthropic API key or Claude Code OAuth token.
key='sk-ant-[A-Za-z0-9_-]{20,}'
# A file or folder called .env, .env.something, something.env or .envrc.
env_file='(^|/)([^/]*\.env|\.env\.[^/]*|\.envrc)(/|$)'

# Read the real objects: "git push" ignores local replacements too.
GIT_NO_REPLACE_OBJECTS=1
export GIT_NO_REPLACE_OBJECTS

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# search <grep options...>: like grep, but "nothing found" is not an error.
# Any other failure of grep stops the script.
search() {
    status=0
    LC_ALL=C grep "$@" || status=$?
    [ "$status" -le 1 ] || exit 2
}

# The commits to be sent, and every file and folder that is new with them.
git rev-list "$commit" --not --remotes=origin >"$tmp/commits"
git rev-list --objects "$commit" --not --remotes=origin >"$tmp/objects"

failed=0

# --- 1. .env files, by name --------------------------------------------------
# The whole tree of each commit. -z keeps spaces and accents in names as they are.
: >"$tmp/names"
while read -r id; do
    git ls-tree -r -z --full-tree --name-only "$id" >"$tmp/tree"
    tr '\000' '\n' <"$tmp/tree" >>"$tmp/names"
done <"$tmp/commits"

# .env.example is the empty template, the one name that is allowed.
sed -e 's#^\.env\.example$##' -e 's#/\.env\.example$#/#' "$tmp/names" >"$tmp/candidates"
search -iE "$env_file" "$tmp/candidates" >"$tmp/env"

if [ -s "$tmp/env" ]; then
    echo "Refused: these .env files would be pushed:"
    sort -u "$tmp/env" | sed 's/^/  /'
    failed=1
fi

# --- 2. keys, by content -----------------------------------------------------
# cat-file prints every new file, folder and commit message in one stream.
# Removing NUL bytes makes UTF-16 text readable, and grep -a reads binary files.
cut -d' ' -f1 "$tmp/objects" >"$tmp/ids"
git cat-file --batch <"$tmp/ids" >"$tmp/raw"
tr -d '\000' <"$tmp/raw" >"$tmp/text"
found=$(search -caE "$key" "$tmp/text")

if [ "$found" != 0 ]; then
    echo "Refused: an Anthropic key would be pushed, in:"
    # Look again one object at a time, only to say where it is.
    while read -r id path; do
        git cat-file -p "$id" >"$tmp/raw"
        tr -d '\000' <"$tmp/raw" >"$tmp/text"
        if [ "$(search -caE "$key" "$tmp/text")" != 0 ]; then
            if [ -n "$path" ]; then
                echo "  $path"
            else
                echo "  the message of commit $id"
            fi
        fi
    done <"$tmp/objects"
    failed=1
fi

if [ "$failed" -ne 0 ]; then
    echo "Deleting a file in a new commit is not enough: remove it from every unpushed commit."
    exit 1
fi
