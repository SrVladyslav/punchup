"""The agent every other agent extends. It talks to Claude through the Agent SDK."""

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing
from dataclasses import dataclass
from typing import Any, ClassVar

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    StreamEvent,
    ToolUseBlock,
    query,
)

from db.prompt_loader import PromptLoader

QueryFn = Callable[..., AsyncIterator[Any]]

# The SDK implements `output_format` as a tool call; it is not a real tool use.
STRUCTURED_OUTPUT_TOOL = "StructuredOutput"


class AgentError(RuntimeError):
    pass


@dataclass
class TextDelta:
    text: str


@dataclass
class ToolUse:
    name: str
    input: dict


@dataclass
class AgentResult:
    text: str
    structured: Any = None


class BaseAgent:
    name: str = "agent"
    prompt_id: int = 0
    model: str | None = None
    tools: tuple[str, ...] = ()
    output_schema: ClassVar[dict | None] = None
    max_turns: int = 3
    timeout_seconds: float = 600

    def __init__(
        self,
        loader: PromptLoader,
        *,
        query_fn: QueryFn = query,
        model: str | None = None,
    ) -> None:
        self._loader = loader
        self._query = query_fn
        self.model = model or self.model

    def build_options(self, system_prompt: str) -> ClaudeAgentOptions:
        return ClaudeAgentOptions(
            system_prompt=system_prompt,
            model=self.model,
            tools=list(self.tools),
            allowed_tools=list(self.tools),
            setting_sources=[],
            strict_mcp_config=True,
            include_partial_messages=True,
            max_turns=self.max_turns,
            output_format=(
                {"type": "json_schema", "schema": self.output_schema}
                if self.output_schema
                else None
            ),
            extra_args={"no-session-persistence": None},
        )

    async def run(
        self,
        message: str,
        on_event: Callable[[TextDelta | ToolUse], None] = lambda _: None,
        **prompt_args: object,
    ) -> AgentResult:
        system_prompt = await self._loader.load(self.prompt_id, **prompt_args)
        options = self.build_options(system_prompt)
        result: ResultMessage | None = None
        try:
            async with asyncio.timeout(self.timeout_seconds):
                # Closing the generator, also on cancel, stops the CLI process.
                async with aclosing(self._query(prompt=message, options=options)) as stream:
                    async for item in stream:
                        if isinstance(item, ResultMessage):
                            result = item
                        else:
                            self._forward(item, on_event)
        except TimeoutError as error:
            raise AgentError(f"{self.name} timed out after {self.timeout_seconds}s") from error
        except Exception as error:
            # The SDK raises after an error result; that result explains it better.
            if result is None or not result.is_error:
                raise AgentError(f"{self.name} failed: {error}") from error

        if result is None:
            raise AgentError(f"{self.name} returned no result")
        if result.is_error or result.subtype != "success":
            detail = result.result or "; ".join(result.errors or []) or result.subtype
            raise AgentError(f"{self.name} failed: {detail}")
        return AgentResult(text=result.result or "", structured=result.structured_output)

    @staticmethod
    def _forward(item: Any, on_event: Callable[[TextDelta | ToolUse], None]) -> None:
        if isinstance(item, StreamEvent):
            delta = item.event.get("delta", {})
            if (
                item.event.get("type") == "content_block_delta"
                and delta.get("type") == "text_delta"
            ):
                on_event(TextDelta(delta["text"]))
        elif isinstance(item, AssistantMessage):
            for block in item.content:
                if isinstance(block, ToolUseBlock) and block.name != STRUCTURED_OUTPUT_TOOL:
                    on_event(ToolUse(block.name, block.input))
