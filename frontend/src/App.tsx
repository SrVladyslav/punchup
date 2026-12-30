import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api/http";
import type { ScriptSummary } from "./api/types";
import { useScriptSocket } from "./api/useScriptSocket";
import { Chat } from "./components/Chat";
import { PromptsTab } from "./components/PromptsTab";
import { RunGraph } from "./components/RunGraph";
import { ScriptList } from "./components/ScriptList";

export function App() {
  const [tab, setTab] = useState<"studio" | "prompts">("studio");
  const [scripts, setScripts] = useState<ScriptSummary[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [warning, setWarning] = useState("");
  const { state, connected, sendMessage, cancel } = useScriptSocket(selected);

  const refresh = useCallback(async () => {
    const list = await api.listScripts();
    setScripts(list);
    return list;
  }, []);

  const started = useRef(false);
  useEffect(() => {
    // StrictMode runs effects twice in development; create only one first script.
    if (started.current) return;
    started.current = true;
    api
      .health()
      .then((health) => {
        if (!health.token_configured)
          setWarning("No CLAUDE_CODE_OAUTH_TOKEN configured; runs may fail. See README.");
      })
      .catch(() => setWarning("The backend is not reachable."));
    refresh()
      .then(async (list) => setSelected(list[0]?.id ?? (await api.createScript()).id))
      .then(refresh)
      .catch((error: Error) => setWarning(error.message));
  }, [refresh]);

  // A script takes its title from its first message.
  const firstMessage = state.messages[0]?.content;
  useEffect(() => {
    if (firstMessage) refresh().catch(() => {});
  }, [firstMessage, refresh]);

  const newScript = async () => {
    const script = await api.createScript();
    await refresh();
    setSelected(script.id);
  };

  return (
    <div className="app">
      <header>
        <strong>punchup</strong>
        <nav>
          <button
            type="button"
            className={tab === "studio" ? "selected" : ""}
            onClick={() => setTab("studio")}
          >
            Studio
          </button>
          <button
            type="button"
            className={tab === "prompts" ? "selected" : ""}
            onClick={() => setTab("prompts")}
          >
            Prompts
          </button>
        </nav>
        <span className="warning">{warning}</span>
      </header>
      {tab === "studio" ? (
        <main>
          <ScriptList
            scripts={scripts}
            selected={selected}
            onSelect={setSelected}
            onNew={newScript}
          />
          <Chat
            key={selected}
            state={state}
            connected={connected}
            onSend={sendMessage}
            onCancel={cancel}
          />
          <RunGraph key={`graph-${selected}`} runs={state.runs} />
        </main>
      ) : (
        <PromptsTab />
      )}
    </div>
  );
}
