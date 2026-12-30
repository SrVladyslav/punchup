# tests

Start the database with `docker compose up -d postgres`, then `uv run pytest`. Each test uses its own throwaway schema, so your data is untouched. `conftest.py` has `FakeQuery`, which replaces the Agent SDK so tests use no subscription quota. Name workflow tests `test_<workflow>.py`.
