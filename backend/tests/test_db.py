import pytest

from db.database import Database
from db.import_prompts import import_prompts, parse
from db.prompt_loader import PromptLoader, PromptNotFoundError
from tests.conftest import DATABASE_URL


async def test_seeded_prompts_start_at_zero(db):
    assert [(p["id"], p["name"]) for p in await db.list_prompts()] == [
        (0, "writer"),
        (1, "reviewer"),
        (2, "motion"),
    ]
    assert (await db.create_prompt("extra", "body"))["id"] == 3


async def test_seeding_keeps_edits(db, schema):
    await db.update_prompt(0, "writer", "edited")

    again = Database(DATABASE_URL, schema=schema)
    await again.connect()
    assert (await again.get_prompt(0))["body"] == "edited"
    await again.close()


async def test_run_events_round_trip_as_json(db):
    script = await db.create_script("s")
    run_id = await db.create_run(script["id"])
    await db.add_run_event(run_id, {"type": "tool_use", "input": {"nested": [1, 2]}})

    runs = await db.list_runs(script["id"])
    assert runs[0]["events"] == [{"type": "tool_use", "input": {"nested": [1, 2]}}]


async def test_loader_fills_arguments_and_leaves_braces_alone(db):
    prompt = await db.create_prompt("args", 'About $topic, reply {"a": 1} $unknown')

    text = await PromptLoader(db).load(prompt["id"], topic="tea")

    assert text == 'About tea, reply {"a": 1} $unknown'


async def test_loader_rejects_unknown_id(db):
    with pytest.raises(PromptNotFoundError):
        await PromptLoader(db).load(99)


def test_parse_skips_instructions_and_index_table():
    text = "<!--\n## 9 example\nno\n-->\n| ID |\n## 3 hook\nLine\n\n## Rules\nx\n## 4 empty\n"

    assert parse(text) == [(3, "hook", "Line\n\n## Rules\nx\n")]


def test_parse_rejects_repeated_ids():
    with pytest.raises(ValueError):
        parse("## 3 a\nx\n## 3 b\ny\n")


async def test_import_overwrites_and_adds(db, tmp_path):
    file = tmp_path / "PROMPTS.md"
    file.write_text("## 0 writer\nnew body\n## 7 hook\nhooks\n", encoding="utf-8")

    assert await import_prompts(db, file) == [(0, "writer"), (7, "hook")]
    assert (await db.get_prompt(0))["body"] == "new body\n"
    assert (await db.get_prompt(7))["name"] == "hook"
