import os

from claude_agent_sdk import query
from litestar import Litestar, get
from litestar.datastructures import State
from litestar.di import Provide

from agents.base import QueryFn
from agents.motion import MotionAgent
from agents.reviewer import ReviewerAgent
from agents.writer import WriterAgent
from api.prompts import prompts_router
from api.run_manager import RunManager
from api.scripts import scripts_router
from api.ws import script_socket
from db.database import DEFAULT_URL, Database
from db.prompt_loader import PromptLoader
from flows.script_workflow import ScriptWorkflow

DEFAULT_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"


@get("/api/health")
async def health() -> dict:
    return {"status": "ok", "token_configured": bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"))}


def create_app(
    database_url: str | None = None, query_fn: QueryFn = query, schema: str | None = None
) -> Litestar:
    if os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError(
            "ANTHROPIC_API_KEY is set, so runs would bill API credits instead of your "
            "Claude subscription. Unset it and start again."
        )
    db = Database(database_url or os.environ.get("DATABASE_URL", DEFAULT_URL), schema=schema)
    loader = PromptLoader(db)
    model = os.environ.get("PUNCHUP_MODEL") or None

    def build_workflow() -> ScriptWorkflow:
        return ScriptWorkflow(
            writer=WriterAgent(loader, query_fn=query_fn, model=model),
            reviewer=ReviewerAgent(loader, query_fn=query_fn, model=model),
            motion=MotionAgent(loader, query_fn=query_fn, model=model),
        )

    runs = RunManager(db, build_workflow)

    async def shutdown() -> None:
        await runs.shutdown()
        await db.close()

    return Litestar(
        route_handlers=[health, prompts_router, scripts_router, script_socket],
        dependencies={
            "db": Provide(lambda: db, sync_to_thread=False),
            "runs": Provide(lambda: runs, sync_to_thread=False),
        },
        state=State(
            {
                "allowed_origins": os.environ.get("PUNCHUP_ORIGINS", DEFAULT_ORIGINS).split(","),
            }
        ),
        on_startup=[db.connect],
        on_shutdown=[shutdown],
    )
