# agents

`base.py` holds `BaseAgent`. It calls `query()` from the Claude Agent SDK, one fresh session per step, isolated from your local Claude settings.

To add an agent, subclass it and set `name` and `prompt_id`. Optional: `model`, `tools` (built-in Claude tools, none by default), `output_schema` (JSON schema for a structured answer), `timeout_seconds`.

```python
class HookAgent(BaseAgent):
    name = "hook"
    prompt_id = 3
```

Then add its default prompt in `knowledge/seed/` and use it in a workflow.
