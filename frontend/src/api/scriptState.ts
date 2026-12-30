import type { Message, Run, RunEvent, Script, ServerMessage } from "./types";

export interface ScriptState {
  script: Script | null;
  messages: Message[];
  runs: Run[];
  notice: string;
}

export const emptyState: ScriptState = { script: null, messages: [], runs: [], notice: "" };

const FINAL_STATUS = {
  run_finished: "completed",
  cancelled: "cancelled",
  error: "failed",
} as const;

function applyEvent(state: ScriptState, event: RunEvent): ScriptState {
  const known = state.runs.some((run) => run.id === event.run_id);
  const runs: Run[] = known
    ? state.runs
    : [...state.runs, { id: event.run_id, status: "running", events: [] }];
  let next: ScriptState = {
    ...state,
    notice: "",
    runs: runs.map((run) =>
      run.id === event.run_id
        ? {
            ...run,
            status: FINAL_STATUS[event.type as keyof typeof FINAL_STATUS] ?? run.status,
            events: [...run.events, event],
          }
        : run,
    ),
  };

  if (event.type === "run_started") {
    next = { ...next, messages: [...next.messages, { role: "user", content: event.message }] };
  } else if (event.type === "run_finished") {
    next = {
      ...next,
      messages: [...next.messages, { role: "assistant", content: event.script }],
      script: next.script && { ...next.script, content: event.script, motion: event.motion },
    };
  }
  return next;
}

export function reduce(state: ScriptState, message: ServerMessage | null): ScriptState {
  if (message === null) return emptyState;
  switch (message.type) {
    case "snapshot":
      return { script: message.script, messages: message.messages, runs: message.runs, notice: "" };
    case "rejected":
      return { ...state, notice: message.message };
    default:
      return applyEvent(state, message);
  }
}
