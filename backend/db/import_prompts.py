"""Copy the prompts written in `db/PROMPTS.md` into the database.

    docker compose exec backend python -m db.import_prompts

A prompt starts at a `## <id> <name>` heading and runs to the next one.
Importing overwrites the prompt with the same id.
"""

import asyncio
import os
import re
from pathlib import Path

from db.database import DEFAULT_URL, Database

PROMPTS_FILE = Path(__file__).with_name("PROMPTS.md")
HEADING = re.compile(r"^## +(\d+) +(.+?) *$", re.MULTILINE)


def parse(text: str) -> list[tuple[int, str, str]]:
    # The first HTML comment holds the instructions and their example.
    text = re.sub(r"<!--.*?-->", "", text, count=1, flags=re.DOTALL)
    matches = list(HEADING.finditer(text))
    prompts = []
    for match, following in zip(matches, [*matches[1:], None]):
        body = text[match.end() : following.start() if following else len(text)].strip()
        if body:
            prompts.append((int(match[1]), match[2], body + "\n"))
    ids = [prompt_id for prompt_id, _, _ in prompts]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Repeated prompt ids in the file: {sorted(ids)}")
    return prompts


async def import_prompts(db: Database, path: Path = PROMPTS_FILE) -> list[tuple[int, str]]:
    prompts = parse(path.read_text(encoding="utf-8-sig"))
    for prompt_id, name, body in prompts:
        await db.upsert_prompt(prompt_id, name, body)
    return [(prompt_id, name) for prompt_id, name, _ in prompts]


async def main() -> None:
    if not PROMPTS_FILE.exists():
        raise SystemExit(f"{PROMPTS_FILE} does not exist. See db/README.md.")
    db = Database(os.environ.get("DATABASE_URL", DEFAULT_URL))
    await db.connect()
    try:
        imported = await import_prompts(db)
    finally:
        await db.close()
    for prompt_id, name in imported:
        print(f"imported #{prompt_id} {name}")
    if not imported:
        print("No prompts found.")


if __name__ == "__main__":
    asyncio.run(main())
