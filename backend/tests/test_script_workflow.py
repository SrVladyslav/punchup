import pytest

from agents.base import AgentError
from flows.events import Activity
from tests.conftest import FakeQuery


async def run(workflow, current_script=""):
    handler = workflow.run(message="A video about tea", topic="tea", current_script=current_script)
    events = [e.data async for e in handler.stream_events() if isinstance(e, Activity)]
    return await handler, events


async def test_approved_first_time(make_workflow):
    fake = FakeQuery(verdicts=[True])
    result, events = await run(make_workflow(fake))

    assert fake.agents == ["writer", "reviewer", "motion"]
    assert result == {
        "script": "writer output 1",
        "motion": "motion output 1",
        "approved": True,
        "revisions": 0,
    }
    assert [e["type"] for e in events][:3] == ["agent_started", "token", "agent_finished"]


async def test_one_revision_passes_feedback_back(make_workflow):
    fake = FakeQuery(verdicts=[False, True])
    result, _ = await run(make_workflow(fake))

    assert fake.agents == ["writer", "reviewer", "writer", "reviewer", "motion"]
    assert "Tighten the hook" in fake.calls[2][1]
    assert "writer output 1" in fake.calls[2][1]
    assert result["script"] == "writer output 2"
    assert result["revisions"] == 1


async def test_stops_after_two_revisions(make_workflow):
    fake = FakeQuery(verdicts=[False, False, False])
    result, _ = await run(make_workflow(fake))

    assert fake.agents.count("writer") == 3
    assert fake.agents[-1] == "motion"
    assert result["approved"] is False
    assert result["revisions"] == 2


async def test_follow_up_sends_the_current_script(make_workflow):
    fake = FakeQuery()
    await run(make_workflow(fake), current_script="OLD SCRIPT")

    assert "OLD SCRIPT" in fake.calls[0][1]


async def test_agent_error_fails_the_run(make_workflow):
    with pytest.raises(AgentError, match="boom"):
        await run(make_workflow(FakeQuery(fail="writer")))
