"""Write a script, review it (with a bounded number of revisions), add motion ideas."""

from workflows import Context, Workflow, step
from workflows.events import StartEvent, StopEvent

from agents.base import AgentResult, BaseAgent, TextDelta, ToolUse
from flows.events import Activity, ApprovedEvent, DraftEvent, ReviseEvent


class ScriptWorkflow(Workflow):
    def __init__(
        self,
        writer: BaseAgent,
        reviewer: BaseAgent,
        motion: BaseAgent,
        max_revisions: int = 2,
    ) -> None:
        # Each agent has its own timeout; the workflow as a whole has none.
        super().__init__(timeout=None)
        self.writer = writer
        self.reviewer = reviewer
        self.motion_agent = motion
        self.max_revisions = max_revisions

    async def _run_agent(
        self,
        ctx: Context,
        agent: BaseAgent,
        round_: int,
        message: str,
        **prompt_args: object,
    ) -> AgentResult:
        step_id = f"{agent.name}-{round_}"

        def emit(type_: str, **data: object) -> None:
            ctx.write_event_to_stream(
                Activity(data={"type": type_, "agent": agent.name, "step_id": step_id, **data})
            )

        def forward(event: TextDelta | ToolUse) -> None:
            if isinstance(event, TextDelta):
                emit("token", text=event.text)
            else:
                emit("tool_use", name=event.name)

        emit("agent_started", round=round_)
        result = await agent.run(message, forward, **prompt_args)
        emit("agent_finished", output=result.text)
        return result

    @step
    async def write(self, ctx: Context, ev: StartEvent | ReviseEvent) -> DraftEvent:
        if isinstance(ev, StartEvent):
            round_ = 0
            await ctx.store.set("message", ev.message)
            await ctx.store.set("topic", ev.topic)
            draft, feedback = ev.current_script, ""
        else:
            round_ = ev.round
            draft, feedback = ev.draft, ev.feedback

        request = await ctx.store.get("message")
        parts = [f"Request:\n{request}"]
        if draft:
            parts.append(f"Current script:\n{draft}")
        if feedback:
            parts.append(f"Reviewer feedback to apply:\n{feedback}")

        result = await self._run_agent(
            ctx,
            self.writer,
            round_,
            "\n\n".join(parts),
            topic=await ctx.store.get("topic"),
        )
        return DraftEvent(round=round_, draft=result.text)

    @step
    async def review(self, ctx: Context, ev: DraftEvent) -> ReviseEvent | ApprovedEvent:
        request = await ctx.store.get("message")
        result = await self._run_agent(
            ctx,
            self.reviewer,
            ev.round,
            f"Request:\n{request}\n\nDraft:\n{ev.draft}",
            round=ev.round + 1,
            max_rounds=self.max_revisions + 1,
        )
        verdict = result.structured
        if not isinstance(verdict, dict) or "approved" not in verdict:
            raise ValueError(f"Reviewer returned no verdict: {result.text!r}")
        approved = bool(verdict["approved"])
        feedback = str(verdict.get("feedback", ""))
        ctx.write_event_to_stream(
            Activity(
                data={
                    "type": "review",
                    "step_id": f"{self.reviewer.name}-{ev.round}",
                    "approved": approved,
                    "feedback": feedback,
                }
            )
        )
        if approved or ev.round >= self.max_revisions:
            return ApprovedEvent(draft=ev.draft, approved=approved, revisions=ev.round)
        return ReviseEvent(round=ev.round + 1, draft=ev.draft, feedback=feedback)

    @step
    async def motion(self, ctx: Context, ev: ApprovedEvent) -> StopEvent:
        result = await self._run_agent(ctx, self.motion_agent, 0, ev.draft)
        return StopEvent(
            result={
                "script": ev.draft,
                "motion": result.text,
                "approved": ev.approved,
                "revisions": ev.revisions,
            }
        )
