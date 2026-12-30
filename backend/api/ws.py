"""WebSocket per script: the client sends `message` or `cancel`, the server streams events."""

import asyncio
from contextlib import suppress

from litestar import WebSocket, websocket
from litestar.di import NamedDependency
from litestar.exceptions import SerializationException, WebSocketDisconnect
from litestar.params import FromPath

from api.run_manager import RunBusyError, RunManager
from db.database import Database


@websocket("/ws/scripts/{script_id:int}")
async def script_socket(
    socket: WebSocket,
    script_id: FromPath[int],
    db: NamedDependency[Database],
    runs: NamedDependency[RunManager],
) -> None:
    # Browsers do not apply CORS to WebSockets, so check the origin ourselves to
    # stop other web pages from spending the subscription.
    origin = socket.headers.get("origin")
    if origin and origin not in socket.app.state.allowed_origins:
        await socket.close(code=4403, reason="Origin not allowed")
        return
    await socket.accept()
    if await db.get_script(script_id) is None:
        await socket.close(code=4404, reason="Unknown script")
        return

    queue = await runs.subscribe(script_id)

    async def send() -> None:
        while True:
            await socket.send_json(await queue.get())

    sender = asyncio.create_task(send())
    try:
        while True:
            try:
                data = await socket.receive_json()
                kind = data.get("type")
                if kind == "cancel":
                    runs.cancel(script_id)
                elif kind == "message" and str(data.get("content", "")).strip():
                    await runs.start(script_id, str(data["content"]).strip())
                else:
                    queue.put_nowait({"type": "rejected", "message": "Unknown or empty request"})
            except RunBusyError as error:
                queue.put_nowait({"type": "rejected", "message": str(error)})
            except (SerializationException, AttributeError):
                queue.put_nowait({"type": "rejected", "message": "Expected a JSON object"})
    except WebSocketDisconnect:
        pass
    finally:
        runs.unsubscribe(script_id, queue)
        sender.cancel()
        with suppress(asyncio.CancelledError, Exception):
            await sender
