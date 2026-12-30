export interface Prompt {
  id: number;
  name: string;
  body: string;
}

export interface ScriptSummary {
  id: number;
  title: string;
}

export interface Script extends ScriptSummary {
  content: string;
  motion: string;
}

export interface Message {
  role: "user" | "assistant";
  content: string;
}

export type RunEvent = { run_id: number } & (
  | { type: "run_started"; message: string }
  | { type: "agent_started"; agent: string; step_id: string; round: number }
  | { type: "token"; agent: string; step_id: string; text: string }
  | { type: "tool_use"; agent: string; step_id: string; name: string }
  | { type: "agent_finished"; agent: string; step_id: string; output: string }
  | { type: "review"; step_id: string; approved: boolean; feedback: string }
  | { type: "run_finished"; script: string; motion: string; approved: boolean; revisions: number }
  | { type: "cancelled" }
  | { type: "error"; message: string }
);

export interface Run {
  id: number;
  status: "running" | "completed" | "failed" | "cancelled" | "interrupted";
  events: RunEvent[];
}

export type ServerMessage =
  | { type: "snapshot"; script: Script; messages: Message[]; runs: Run[] }
  | { type: "rejected"; message: string }
  | RunEvent;
