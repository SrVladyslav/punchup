# backend

Litestar on Python 3.13, managed with uv.

| Folder | Content |
| --- | --- |
| [agents](agents/README.md) | `BaseAgent` and the agents built on it |
| [flows](flows/README.md) | LlamaIndex workflows |
| [knowledge](knowledge/README.md) | Default prompts |
| [db](db/README.md) | PostgreSQL, the prompt loader and prompt import |
| [api](api/README.md) | REST, WebSocket and run management |
| [tests](tests/README.md) | Tests |

`app.py` wires everything together. Run the tests with `uv run pytest` (needs `docker compose up -d postgres`). Lint and format with `uv run ruff check --fix .` and `uv run ruff format .`.

Settings come from environment variables: `DATABASE_URL`, `PUNCHUP_MODEL` and `PUNCHUP_ORIGINS` (browser origins allowed to open the WebSocket).
