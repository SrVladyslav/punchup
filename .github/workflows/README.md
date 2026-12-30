# workflows

`ci.yml` runs on pushes to `main`, on pull requests and by hand. Every Monday only the dependency audits run.

| Job | What it checks |
| --- | --- |
| Backend | Ruff lint and format, pytest against a throwaway PostgreSQL |
| Frontend | Biome lint and format, types, Vitest, build |
| Dependency audits | `npm audit` and `pip-audit` on the lockfiles |
| Shell scripts | Syntax and shellcheck of `scripts/*.sh`, and the tests of the secret checks |

Run most of it locally with `sh scripts/test.sh`. Dependency update settings are in `../dependabot.yml`.
