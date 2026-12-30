#!/bin/sh
# Tests check-secrets.sh, check-env.sh and push.sh in throwaway repositories. Your own
# repository and remote are never touched.
#
# Usage: sh scripts/test-check-secrets.sh

set -eu

scripts=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Your own git settings (hooks, signing) must not change the results.
GIT_CONFIG_GLOBAL=/dev/null
GIT_CONFIG_NOSYSTEM=1
GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com
GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com
export GIT_CONFIG_GLOBAL GIT_CONFIG_NOSYSTEM
export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL

# A fake key, written in two halves so that this file does not look like it holds one.
key="sk-ant-""oat01-FAKEfakeFAKEfake_0123456789"

passed=0
broken=0

# A fresh repository with one commit already pushed to a local "origin".
new_repo() {
    cd "$work"
    rm -rf repo origin.git
    git init -q --bare -b main origin.git
    git init -q -b main repo
    cd repo
    git config core.autocrlf false
    git remote add origin ../origin.git
    mkdir scripts
    cp "$scripts/check-secrets.sh" "$scripts/check-env.sh" "$scripts/push.sh" scripts/
    echo 'exit 0' >scripts/test.sh # push.sh runs it: a stand-in that passes.
    echo hello >readme.txt
    git add -A
    git commit -qm base
    git push -q origin main
}

# put <file> <content>
put() {
    mkdir -p "$(dirname "$1")"
    printf '%s\n' "$2" >"$1"
}

commit() {
    git add -A -f
    git commit -qm "${1:-change}"
}

result() {
    if [ "$1" = ok ]; then
        passed=$((passed + 1))
        echo "ok    $2"
    else
        broken=$((broken + 1))
        echo "FAIL  $2"
        sed 's/^/        /' "$work/out"
    fi
}

# expect <allowed|refused> <name> [commit]
expect() {
    status=0
    sh scripts/check-secrets.sh "${3:-HEAD}" >"$work/out" 2>&1 || status=$?
    got=allowed
    [ "$status" -eq 0 ] || got=refused
    if grep -qF "$key" "$work/out"; then
        result no "$2 (the key was printed)"
    elif [ "$got" = "$1" ]; then
        result ok "$1: $2"
    else
        result no "$2 (expected $1)"
    fi
}

echo "check-secrets.sh"

new_repo
expect allowed "nothing new to push"
put notes.txt "sk-test and sk-ant-short are not keys"
put .env.example "CLAUDE_CODE_OAUTH_TOKEN="
put sub/.env.example "PUNCHUP_MODEL="
put environment.ts "export const env = 1"
commit
expect allowed "ordinary files and an empty .env.example"

for name in .env sub/.env .ENV prod.env .env.local .envrc .env.example.env \
    "my folder ñ/.env" .env/settings.txt; do
    new_repo
    put "$name" "PASSWORD=hunter2"
    commit
    expect refused "file $name"
done

for name in config.py .env.example "docs/my notes ñ.md"; do
    new_repo
    put "$name" "token = $key"
    commit
    expect refused "key in $name"
done

new_repo
printf 'PK\000\001\002 %s \000\377' "$key" >blob.bin
commit
expect refused "key in a binary file"

new_repo
printf 'token=%s\r\n' "$key" | iconv -f UTF-8 -t UTF-16 >utf16.txt
commit
expect refused "key in a UTF-16 file"

new_repo
put a.txt a
commit "oops $key"
expect refused "key in a commit message"

new_repo
put .env "PASSWORD=hunter2"
commit
git rm -q .env
commit "remove it"
expect refused ".env added, then deleted before the push"

new_repo
put a.txt "$key"
commit
put a.txt clean
commit "remove it"
expect refused "key added, then removed before the push"

new_repo
git checkout -qb side
put a.txt "$key"
commit
git rm -q a.txt
commit "remove it"
git checkout -q main
put b.txt b
commit
git merge -q --no-ff -m merge side
expect refused "key arriving through a merged branch"

new_repo
put a.txt "$key"
commit
git replace HEAD HEAD~1
expect refused "key hidden locally with git replace"

new_repo
expect refused "a commit that does not exist" no-such-commit

# env_case <allowed|refused> <name>
env_case() {
    status=0
    sh scripts/check-env.sh >"$work/out" 2>&1 || status=$?
    got=allowed
    [ "$status" -eq 0 ] || got=refused
    if [ "$got" = "$1" ]; then
        result ok "$1: $2"
    else
        result no "$2 (expected $1)"
    fi
}

# A repository whose .gitignore ignores .env, as the real one does.
env_repo() {
    new_repo
    echo .env >.gitignore
    commit "ignore .env"
}

echo
echo "check-env.sh"

new_repo
env_case refused ".gitignore without a .env rule"

env_repo
put .env "PASSWORD=hunter2"
put .env.example "PASSWORD="
env_case allowed "an ignored .env next to .env.example"

env_repo
put .env "PASSWORD=hunter2"
git add -f .env
env_case refused "a staged .env"

env_repo
put prod.env "PASSWORD=hunter2"
env_case refused "a new env file that is not ignored"

env_repo
put .env "PASSWORD=hunter2"
commit
git rm -q .env
commit "remove it"
env_case refused "an unpushed commit that held .env"

# push_case <pushed|refused> <name> <message>
# Runs push.sh on whatever the test just prepared and looks at what reached origin.
push_case() {
    before=$(git -C ../origin.git rev-parse main)
    status=0
    sh scripts/push.sh "$3" >"$work/out" 2>&1 || status=$?
    after=$(git -C ../origin.git rev-parse main)
    got=refused
    if [ "$status" -eq 0 ] && [ "$after" = "$(git rev-parse HEAD)" ]; then
        got=pushed
    elif [ "$after" != "$before" ]; then
        got=leaked
    fi
    # A message holding a key is echoed by the shell that typed it, so skip that one.
    if [ "$3" = "${3#*"$key"}" ] && grep -qF "$key" "$work/out"; then
        result no "$2 (the key was printed)"
    elif [ "$got" = "$1" ]; then
        result ok "$1: $2"
    else
        result no "$2 (expected $1, got $got)"
    fi
}

echo
echo "push.sh"

new_repo
put a.txt a
push_case pushed "a clean change" "add a"

for name in .env sub/prod.env; do
    new_repo
    base=$(git rev-parse HEAD)
    put "$name" "PASSWORD=hunter2"
    push_case refused "$name in the folder" "add file"
    if [ "$(git rev-parse HEAD)" = "$base" ]; then
        result ok "  and it was never committed"
    else
        result no "$name was committed"
    fi
done

new_repo
put a.txt "$key"
push_case refused "key in a new file" "add a"

new_repo
printf '%s\n' "$key" | iconv -f UTF-8 -t UTF-16 >utf16.txt
push_case refused "key in a new UTF-16 file" "add file"

new_repo
put a.txt a
push_case refused "key in the commit message" "oops $key"

new_repo
put .env "PASSWORD=hunter2"
commit
git rm -q .env
commit "remove it"
put a.txt a
push_case refused "an older unpushed commit that held .env" "add a"

echo
echo "$passed passed, $broken failed"
[ "$broken" -eq 0 ]
