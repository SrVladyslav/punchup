from litestar import Router, get, post
from litestar.di import NamedDependency
from litestar.exceptions import NotFoundException
from litestar.params import FromPath

from db.database import Database


@get("/")
async def list_scripts(db: NamedDependency[Database]) -> list[dict]:
    return await db.list_scripts()


@post("/")
async def create_script(db: NamedDependency[Database]) -> dict:
    return await db.create_script("New script")


@get("/{script_id:int}")
async def get_script(script_id: FromPath[int], db: NamedDependency[Database]) -> dict:
    script = await db.get_script(script_id)
    if script is None:
        raise NotFoundException(f"No script with id {script_id}")
    return {
        **script,
        "messages": await db.list_messages(script_id),
        "runs": await db.list_runs(script_id),
    }


scripts_router = Router("/api/scripts", route_handlers=[list_scripts, create_script, get_script])
