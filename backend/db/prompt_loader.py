"""Fetch a prompt by id and fill in its `$placeholders`."""

import logging
from string import Template

from db.database import Database

log = logging.getLogger(__name__)


class PromptNotFoundError(LookupError):
    pass


class PromptLoader:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def load(self, prompt_id: int, **args: object) -> str:
        prompt = await self._db.get_prompt(prompt_id)
        if prompt is None:
            raise PromptNotFoundError(f"No prompt with id {prompt_id}")
        template = Template(prompt["body"])
        missing = [name for name in template.get_identifiers() if name not in args]
        if missing:
            log.warning("Prompt %s has unfilled placeholders: %s", prompt_id, missing)
        return template.safe_substitute(args)
