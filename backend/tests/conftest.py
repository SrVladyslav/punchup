"""Fakes so that no test spends subscription usage."""

import asyncio
import os
import uuid

import asyncpg
import pytest
from claude_agent_sdk import ResultMessage, StreamEvent

from agents.motion import MotionAgent
from agents.reviewer import ReviewerAgent
from agents.writer import WriterAgent
from db.database import DEFAULT_URL, Database
from db.prompt_loader import PromptLoader
from flows.script_workflow import ScriptWorkflow


def result_message(text="", structured=None, is_error=False) -> ResultMessage:
    return ResultMessage(
        subtype="error_during_execution" if is_error else "success",
        duration_ms=1,
        duration_api_ms=1,
        is_error=is_error,
        num_turns=1,
        session_id="test",
        result=text,
        structured_output=structured,
    )


class FakeQuery:
    """Stands in for `claude_agent_sdk.query`.

    `verdicts` are the reviewer's answers in order. `hang` names an agent that
    never finishes, `fail` one that returns an error.
    """

    def __init__(self, verdicts=(True,), hang=None, fail=None):
        self.verdicts = list(verdicts)
        self.hang, self.fail = hang, fail
        self.calls: list[tuple[str, str, object]] = []
        self.closed: list[str] = []

    async def __call__(self, *, prompt, options):
        if options.output_format:
            agent = "reviewer"
        elif "motion designer" in options.system_prompt:
            agent = "motion"
        else:
            agent = "writer"
        self.calls.append((agent, prompt, options))
        try:
            if agent == self.hang:
                await asyncio.Event().wait()
            if agent == self.fail:
                yield result_message("boom", is_error=True)
                return
            number = sum(1 for name, _, _ in self.calls if name == agent)
            text = f"{agent} output {number}"
            yield StreamEvent(
                uuid="u",
                session_id="test",
                event={
                    "type": "content_block_delta",
                    "delta": {"type": "text_delta", "text": text},
                },
            )
            verdict = None
            if agent == "reviewer":
                approved = self.verdicts.pop(0) if self.verdicts else False
                verdict = {"approved": approved, "feedback": "" if approved else "Tighten the hook"}
            yield result_message(text, verdict)
        finally:
            self.closed.append(agent)

    @property
    def agents(self) -> list[str]:
        return [name for name, _, _ in self.calls]


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


DATABASE_URL = os.environ.get("TEST_DATABASE_URL", DEFAULT_URL)


async def _execute(sql: str) -> None:
    connection = await asyncpg.connect(DATABASE_URL, timeout=5)
    try:
        await connection.execute(sql)
    finally:
        await connection.close()


@pytest.fixture
def schema():
    """A throwaway schema, so tests never touch your data."""
    name = f"test_{uuid.uuid4().hex}"
    asyncio.run(_execute(f"CREATE SCHEMA {name}"))
    yield name
    asyncio.run(_execute(f"DROP SCHEMA {name} CASCADE"))


@pytest.fixture
async def db(schema):
    database = Database(DATABASE_URL, schema=schema)
    await database.connect()
    yield database
    await database.close()


@pytest.fixture
def make_workflow(db):
    def make(fake: FakeQuery, max_revisions: int = 2) -> ScriptWorkflow:
        loader = PromptLoader(db)
        return ScriptWorkflow(
            writer=WriterAgent(loader, query_fn=fake),
            reviewer=ReviewerAgent(loader, query_fn=fake),
            motion=MotionAgent(loader, query_fn=fake),
            max_revisions=max_revisions,
        )

    return make
