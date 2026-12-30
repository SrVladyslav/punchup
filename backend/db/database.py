"""PostgreSQL storage for prompts, scripts, chat messages and run history."""

import json
from pathlib import Path

import asyncpg

SEED_DIR = Path(__file__).parent.parent / "knowledge" / "seed"
DEFAULT_URL = "postgresql://admin:admin@127.0.0.1:5432/punchup"

SCHEMA = """
CREATE TABLE IF NOT EXISTS prompts (
    id integer PRIMARY KEY,
    name text NOT NULL,
    body text NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS scripts (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title text NOT NULL,
    content text NOT NULL DEFAULT '',
    motion text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS messages (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    script_id integer NOT NULL REFERENCES scripts(id),
    role text NOT NULL,
    content text NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    script_id integer NOT NULL REFERENCES scripts(id),
    status text NOT NULL DEFAULT 'running'
);
CREATE TABLE IF NOT EXISTS run_events (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id integer NOT NULL REFERENCES runs(id),
    data jsonb NOT NULL
);
"""


async def _init_connection(connection: asyncpg.Connection) -> None:
    await connection.set_type_codec(
        "jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog"
    )


class Database:
    def __init__(
        self, url: str = DEFAULT_URL, *, schema: str | None = None, seed_dir: Path = SEED_DIR
    ) -> None:
        self._url = url
        self._schema = schema  # tests use a throwaway schema
        self._seed_dir = seed_dir
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        settings = {"search_path": self._schema} if self._schema else None
        self._pool = await asyncpg.create_pool(
            self._url, min_size=1, max_size=5, init=_init_connection, server_settings=settings
        )
        await self._pool.execute(SCHEMA)
        await self._seed_prompts()
        # Runs left "running" by a previous process can never finish.
        await self._pool.execute("UPDATE runs SET status = 'interrupted' WHERE status = 'running'")

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()

    async def _all(self, sql: str, *params: object) -> list[dict]:
        return [dict(row) for row in await self._pool.fetch(sql, *params)]

    async def _one(self, sql: str, *params: object) -> dict | None:
        row = await self._pool.fetchrow(sql, *params)
        return dict(row) if row else None

    async def _seed_prompts(self) -> None:
        """Load `<id>_<name>.md` files, never overwriting an existing prompt."""
        for file in sorted(self._seed_dir.glob("*_*.md")):
            prompt_id, name = file.stem.split("_", 1)
            await self._pool.execute(
                "INSERT INTO prompts (id, name, body) VALUES ($1, $2, $3) "
                "ON CONFLICT (id) DO NOTHING",
                int(prompt_id),
                name,
                file.read_text(encoding="utf-8"),
            )

    # Prompts

    async def list_prompts(self) -> list[dict]:
        return await self._all("SELECT * FROM prompts ORDER BY id")

    async def get_prompt(self, prompt_id: int) -> dict | None:
        return await self._one("SELECT * FROM prompts WHERE id = $1", prompt_id)

    async def create_prompt(self, name: str, body: str) -> dict:
        return await self._one(
            "INSERT INTO prompts (id, name, body) "
            "SELECT COALESCE(MAX(id) + 1, 0), $1, $2 FROM prompts RETURNING *",
            name,
            body,
        )

    async def update_prompt(self, prompt_id: int, name: str, body: str) -> dict | None:
        return await self._one(
            "UPDATE prompts SET name = $2, body = $3, updated_at = now() WHERE id = $1 RETURNING *",
            prompt_id,
            name,
            body,
        )

    async def upsert_prompt(self, prompt_id: int, name: str, body: str) -> None:
        await self._pool.execute(
            "INSERT INTO prompts (id, name, body) VALUES ($1, $2, $3) ON CONFLICT (id) "
            "DO UPDATE SET name = excluded.name, body = excluded.body, updated_at = now()",
            prompt_id,
            name,
            body,
        )

    # Scripts and chat

    async def list_scripts(self) -> list[dict]:
        return await self._all("SELECT id, title, created_at FROM scripts ORDER BY id DESC")

    async def create_script(self, title: str) -> dict:
        return await self._one("INSERT INTO scripts (title) VALUES ($1) RETURNING *", title)

    async def get_script(self, script_id: int) -> dict | None:
        return await self._one("SELECT * FROM scripts WHERE id = $1", script_id)

    async def save_script(self, script_id: int, content: str, motion: str) -> None:
        await self._pool.execute(
            "UPDATE scripts SET content = $2, motion = $3 WHERE id = $1",
            script_id,
            content,
            motion,
        )

    async def rename_script(self, script_id: int, title: str) -> None:
        await self._pool.execute("UPDATE scripts SET title = $2 WHERE id = $1", script_id, title)

    async def add_message(self, script_id: int, role: str, content: str) -> None:
        await self._pool.execute(
            "INSERT INTO messages (script_id, role, content) VALUES ($1, $2, $3)",
            script_id,
            role,
            content,
        )

    async def list_messages(self, script_id: int) -> list[dict]:
        return await self._all(
            "SELECT role, content FROM messages WHERE script_id = $1 ORDER BY id", script_id
        )

    # Runs

    async def create_run(self, script_id: int) -> int:
        return await self._pool.fetchval(
            "INSERT INTO runs (script_id) VALUES ($1) RETURNING id", script_id
        )

    async def finish_run(self, run_id: int, status: str) -> None:
        await self._pool.execute("UPDATE runs SET status = $2 WHERE id = $1", run_id, status)

    async def add_run_event(self, run_id: int, event: dict) -> None:
        await self._pool.execute(
            "INSERT INTO run_events (run_id, data) VALUES ($1, $2)", run_id, event
        )

    async def list_runs(self, script_id: int) -> list[dict]:
        runs = await self._all(
            "SELECT id, status FROM runs WHERE script_id = $1 ORDER BY id", script_id
        )
        for run in runs:
            rows = await self._all(
                "SELECT data FROM run_events WHERE run_id = $1 ORDER BY id", run["id"]
            )
            run["events"] = [row["data"] for row in rows]
        return runs
