from dataclasses import dataclass

from litestar import Router, get, post, put
from litestar.di import NamedDependency
from litestar.exceptions import NotFoundException, ValidationException
from litestar.params import FromPath, JSONBody

from db.database import Database


@dataclass
class PromptData:
    name: str
    body: str

    def check(self) -> None:
        if not self.name.strip() or not self.body.strip():
            raise ValidationException("name and body must not be empty")


@get("/")
async def list_prompts(db: NamedDependency[Database]) -> list[dict]:
    return await db.list_prompts()


@post("/")
async def create_prompt(data: JSONBody[PromptData], db: NamedDependency[Database]) -> dict:
    data.check()
    return await db.create_prompt(data.name, data.body)


@put("/{prompt_id:int}")
async def update_prompt(
    prompt_id: FromPath[int], data: JSONBody[PromptData], db: NamedDependency[Database]
) -> dict:
    data.check()
    prompt = await db.update_prompt(prompt_id, data.name, data.body)
    if prompt is None:
        raise NotFoundException(f"No prompt with id {prompt_id}")
    return prompt


prompts_router = Router("/api/prompts", route_handlers=[list_prompts, create_prompt, update_prompt])
