"""Runs workflows in the background and broadcasts their events.

A run belongs to a script, not to a socket: closing the browser does not stop it,
and a client that connects mid-run receives everything that already happened.
"""

import asyncio
import logging
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field

from db.database import Database
from flows.events import Activity
from flows.script_workflow import ScriptWorkflow

log = logging.getLogger(__name__)


class RunBusyError(RuntimeError):
    pass


@dataclass
class ActiveRun:
    run_id: int = 0
    events: list[dict] = field(default_factory=list)
    task: asyncio.Task | None = None
    finishing: bool = False


class RunManager:
    def __init__(self, db: Database, workflow_factory: Callable[[], ScriptWorkflow]) -> None:
        self._db = db
        self._workflow_factory = workflow_factory
        self._active: dict[int, ActiveRun] = {}
        self._subscribers: dict[int, set[asyncio.Queue]] = {}
        # Database writes and the events that announce them happen under this lock,
        # so a snapshot never misses or repeats one.
        self._lock = asyncio.Lock()

    async def subscribe(self, script_id: int) -> asyncio.Queue:
        """Return a queue whose first item is a snapshot, followed by live events."""
        queue: asyncio.Queue = asyncio.Queue()
        async with self._lock:
            runs = await self._db.list_runs(script_id)
            active = self._active.get(script_id)
            for run in runs:
                if active and run["id"] == active.run_id:
                    run["events"] = list(active.events)
            queue.put_nowait(
                {
                    "type": "snapshot",
                    "script": await self._db.get_script(script_id),
                    "messages": await self._db.list_messages(script_id),
                    "runs": runs,
                }
            )
            self._subscribers.setdefault(script_id, set()).add(queue)
        return queue

    def unsubscribe(self, script_id: int, queue: asyncio.Queue) -> None:
        self._subscribers.get(script_id, set()).discard(queue)

    async def start(self, script_id: int, message: str) -> None:
        if script_id in self._active:
            raise RunBusyError("A run is already in progress for this script")
        # Reserve the slot before the first await, so two messages cannot both start.
        run = self._active[script_id] = ActiveRun()
        try:
            async with self._lock:
                script = await self._db.get_script(script_id)
                history = await self._db.list_messages(script_id)
                if not history:
                    await self._db.rename_script(script_id, message.strip().splitlines()[0][:60])
                topic = history[0]["content"] if history else message
                await self._db.add_message(script_id, "user", message)
                run.run_id = await self._db.create_run(script_id)
                await self._publish(script_id, run, {"type": "run_started", "message": message})
        except BaseException:
            del self._active[script_id]
            raise
        run.task = asyncio.create_task(
            self._execute(script_id, run, message, topic, script["content"])
        )

    def cancel(self, script_id: int) -> None:
        run = self._active.get(script_id)
        if run and run.task and not run.finishing:
            run.task.cancel()

    async def shutdown(self) -> None:
        for script_id in list(self._active):
            self.cancel(script_id)
        tasks = [run.task for run in self._active.values() if run.task]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _publish(self, script_id: int, run: ActiveRun, event: dict) -> None:
        """Call with the lock held."""
        event = {**event, "run_id": run.run_id}
        # Tokens are too chatty to store; `agent_finished` carries the full text.
        if event["type"] != "token":
            await self._db.add_run_event(run.run_id, event)
        run.events.append(event)
        for queue in self._subscribers.get(script_id, ()):
            queue.put_nowait(event)

    async def _execute(
        self, script_id: int, run: ActiveRun, message: str, topic: str, current_script: str
    ) -> None:
        status, final, result = "failed", {"type": "error", "message": "Run failed"}, None
        handler = None
        try:
            handler = self._workflow_factory().run(
                message=message, topic=topic, current_script=current_script
            )
            async for event in handler.stream_events():
                if isinstance(event, Activity):
                    async with self._lock:
                        await self._publish(script_id, run, event.data)
            result = await handler
            status, final = "completed", {"type": "run_finished", **result}
        except asyncio.CancelledError:
            if handler is not None:
                with suppress(Exception, asyncio.CancelledError):
                    await handler.cancel_run()
                    await handler
            status, final = "cancelled", {"type": "cancelled"}
        except Exception as error:
            log.exception("Run %s failed", run.run_id)
            final = {"type": "error", "message": str(error)}
        finally:
            run.finishing = True
            try:
                async with self._lock:
                    if status == "completed":
                        await self._db.save_script(script_id, result["script"], result["motion"])
                        await self._db.add_message(script_id, "assistant", result["script"])
                    await self._db.finish_run(run.run_id, status)
                    await self._publish(script_id, run, final)
                    del self._active[script_id]
            finally:
                self._active.pop(script_id, None)
