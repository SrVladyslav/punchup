import { type FormEvent, useEffect, useState } from "react";
import { api } from "../api/http";
import type { Prompt } from "../api/types";

const NEW: Prompt = { id: -1, name: "", body: "" };

export function PromptsTab() {
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [draft, setDraft] = useState<Prompt>(NEW);
  const [status, setStatus] = useState("");

  useEffect(() => {
    api
      .listPrompts()
      .then((list) => {
        setPrompts(list);
        setDraft(list[0] ?? NEW);
      })
      .catch((error: Error) => setStatus(error.message));
  }, []);

  const edit = (next: Prompt) => {
    setDraft(next);
    setStatus("");
  };

  const save = async (event: FormEvent) => {
    event.preventDefault();
    try {
      const saved =
        draft.id === NEW.id
          ? await api.createPrompt(draft.name, draft.body)
          : await api.updatePrompt(draft);
      setPrompts(await api.listPrompts());
      setDraft(saved);
      setStatus("Saved. The next run uses it.");
    } catch (error) {
      setStatus((error as Error).message);
    }
  };

  return (
    <div className="prompts">
      <aside className="sidebar">
        <button type="button" className="primary" onClick={() => edit(NEW)}>
          + New prompt
        </button>
        <ul>
          {prompts.map((prompt) => (
            <li key={prompt.id}>
              <button
                type="button"
                className={prompt.id === draft.id ? "item selected" : "item"}
                onClick={() => edit(prompt)}
              >
                #{prompt.id} {prompt.name}
              </button>
            </li>
          ))}
        </ul>
      </aside>
      <form onSubmit={save}>
        <label>
          Name
          <input value={draft.name} onChange={(e) => edit({ ...draft, name: e.target.value })} />
        </label>
        <label className="grow">
          Prompt. Use $name for a value the agent fills in.
          <textarea value={draft.body} onChange={(e) => edit({ ...draft, body: e.target.value })} />
        </label>
        <div className="row">
          <button
            type="submit"
            className="primary"
            disabled={!draft.name.trim() || !draft.body.trim()}
          >
            Save
          </button>
          <span>{status}</span>
        </div>
      </form>
    </div>
  );
}
