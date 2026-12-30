# scripts

Shell scripts for Linux and Windows. On Windows run them from Git Bash, or call `sh` as shown. Docker must be running.

| Command | What it does |
| --- | --- |
| `sh scripts/test.sh [pytest options]` | Checks that no `.env` can reach git, then lints and tests the backend and the frontend. Ruff fixes what it can |
| `sh scripts/push.sh "message"` | Runs `test.sh`, then commits **every change** and pushes. Refuses to commit or push secrets (see below) |
| `sh scripts/check-env.sh` | Fails if a `.env` file is not ignored by git, or waits in an unpushed commit. `test.sh` runs it |
| `sh scripts/check-secrets.sh` | Fails if a push would send a `.env` file or an Anthropic key. `push.sh` runs it |
| `sh scripts/test-check-secrets.sh` | Tests both checks and `push.sh` in throwaway repositories. Docker is not needed |
| `sh scripts/db-backup.sh` | Writes `backups/punchup-<date>.dump` (gitignored) |
| `sh scripts/db-restore.sh <file>` | **Replaces the whole database** with a backup |

## Secrets

`push.sh` checks every commit that GitHub does not have yet, so deleting a secret in a later commit is not enough. It refuses `.env` files (`.env.example` is allowed) and Anthropic keys, also in binary files, UTF-16 files and commit messages.

A plain `git push` skips these checks, and a key inside a zip or encoded text is not detected.

`db-backup.ps1` and `db-restore.ps1` do the same as the `.sh` versions from PowerShell.

The dump holds your prompts, scripts and chats, so only share it with people who may read them.
