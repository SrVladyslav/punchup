# api

- `prompts.py`: list, create and update prompts.
- `scripts.py`: list, create and read scripts.
- `ws.py`: `/ws/scripts/{id}`. The client sends `{"type": "message", "content": …}` or `{"type": "cancel"}`. The server first sends a `snapshot`, then live events.
- `run_manager.py`: runs workflows in the background. Closing the browser does not stop a run.
