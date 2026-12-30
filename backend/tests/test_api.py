import pytest
from litestar.testing import TestClient

from app import create_app
from tests.conftest import DATABASE_URL, FakeQuery


def client_for(fake, schema):
    return TestClient(create_app(DATABASE_URL, query_fn=fake, schema=schema))


def receive_until(socket, *types):
    events = []
    while True:
        events.append(socket.receive_json(timeout=5))
        if events[-1]["type"] in types:
            return events


def test_run_streams_events_in_order_and_persists(schema):
    with client_for(FakeQuery(verdicts=[False, True]), schema) as client:
        script_id = client.post("/api/scripts").json()["id"]
        with client.websocket_connect(f"/ws/scripts/{script_id}") as socket:
            assert socket.receive_json(timeout=5)["type"] == "snapshot"
            socket.send_json({"type": "message", "content": "A video about tea"})
            events = receive_until(socket, "run_finished", "error")

        types = [e["type"] for e in events]
        assert types[0] == "run_started"
        assert types[-1] == "run_finished"
        assert [e["agent"] for e in events if e["type"] == "agent_started"] == [
            "writer", "reviewer", "writer", "reviewer", "motion",
        ]  # fmt: skip

        saved = client.get(f"/api/scripts/{script_id}").json()
        assert saved["title"] == "A video about tea"
        assert saved["content"] == "writer output 2"
        assert saved["runs"][0]["status"] == "completed"
        assert "token" not in [e["type"] for e in saved["runs"][0]["events"]]


def test_reconnect_mid_run_then_cancel(schema):
    fake = FakeQuery(hang="reviewer")
    with client_for(fake, schema) as client:
        script_id = client.post("/api/scripts").json()["id"]
        url = f"/ws/scripts/{script_id}"
        with client.websocket_connect(url) as socket:
            socket.receive_json(timeout=5)
            socket.send_json({"type": "message", "content": "tea"})
            while socket.receive_json(timeout=5).get("agent") != "reviewer":
                pass

        with client.websocket_connect(url) as socket:
            snapshot = socket.receive_json(timeout=5)
            assert "token" in [e["type"] for e in snapshot["runs"][0]["events"]]
            socket.send_json({"type": "message", "content": "again"})
            assert socket.receive_json(timeout=5)["type"] == "rejected"
            socket.send_json({"type": "cancel"})
            assert receive_until(socket, "cancelled", "error")[-1]["type"] == "cancelled"

        assert "reviewer" in fake.closed
        assert client.get(f"/api/scripts/{script_id}").json()["runs"][0]["status"] == "cancelled"


def test_prompt_crud(schema):
    with client_for(FakeQuery(), schema) as client:
        created = client.post("/api/prompts", json={"name": "n", "body": "b"}).json()
        updated = client.put(f"/api/prompts/{created['id']}", json={"name": "n", "body": "c"})

        assert updated.json()["body"] == "c"
        assert client.put("/api/prompts/99", json={"name": "n", "body": "c"}).status_code == 404
        assert client.post("/api/prompts", json={"name": " ", "body": "b"}).status_code == 400


def test_refuses_to_start_with_an_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        create_app()
