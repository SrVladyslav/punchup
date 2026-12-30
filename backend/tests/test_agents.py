import pytest

from agents.base import AgentError, TextDelta
from agents.reviewer import ReviewerAgent
from agents.writer import WriterAgent
from db.prompt_loader import PromptLoader
from tests.conftest import FakeQuery


async def test_agent_streams_text_and_returns_result(db):
    seen = []
    agent = WriterAgent(PromptLoader(db), query_fn=FakeQuery())

    result = await agent.run("hello", seen.append, topic="tea")

    assert result.text == "writer output 1"
    assert seen == [TextDelta("writer output 1")]


async def test_options_isolate_the_agent_from_local_settings(db):
    fake = FakeQuery()
    await ReviewerAgent(PromptLoader(db), query_fn=fake).run("x", round=1, max_rounds=3)

    options = fake.calls[0][2]
    assert options.tools == []
    assert options.setting_sources == []
    assert options.strict_mcp_config is True
    assert options.output_format["type"] == "json_schema"


async def test_timeout_closes_the_query(db):
    fake = FakeQuery(hang="writer")
    agent = WriterAgent(PromptLoader(db), query_fn=fake)
    agent.timeout_seconds = 0.05

    with pytest.raises(AgentError, match="timed out"):
        await agent.run("hello")
    assert fake.closed == ["writer"]
