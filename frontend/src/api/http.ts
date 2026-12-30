import type { Prompt, Script, ScriptSummary } from "./types";

async function request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new Error(`${method} ${path} failed (${response.status})`);
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<{ token_configured: boolean }>("/api/health"),
  listScripts: () => request<ScriptSummary[]>("/api/scripts"),
  createScript: () => request<Script>("/api/scripts", "POST"),
  listPrompts: () => request<Prompt[]>("/api/prompts"),
  createPrompt: (name: string, body: string) =>
    request<Prompt>("/api/prompts", "POST", { name, body }),
  updatePrompt: ({ id, name, body }: Prompt) =>
    request<Prompt>(`/api/prompts/${id}`, "PUT", { name, body }),
};
