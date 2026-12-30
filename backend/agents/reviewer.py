from typing import ClassVar

from agents.base import BaseAgent


class ReviewerAgent(BaseAgent):
    """The test agent: approves a draft or sends it back with feedback."""

    name = "reviewer"
    prompt_id = 1
    output_schema: ClassVar = {
        "type": "object",
        "properties": {
            "approved": {"type": "boolean"},
            "feedback": {"type": "string"},
        },
        "required": ["approved", "feedback"],
        "additionalProperties": False,
    }
