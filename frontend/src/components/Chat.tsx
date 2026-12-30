import { type FormEvent, useEffect, useRef, useState } from "react";
import type { ScriptState } from "../api/scriptState";
import type { Run } from "../api/types";

interface Props {
  state: ScriptState;
  connected: boolean;
  onSend: (content: string) => boolean;
  onCancel: () => void;
}

/** What the running workflow is writing right now. */
function liveText(run: Run): { agent: string; text: string } | null {
  let live: { agent: string; text: string } | null = null;
  for (const event of run.events) {
    if (event.type === "agent_started") live = { agent: event.agent, text: "" };
    else if (event.type === "token" && live) live.text += event.text;
  }
  return live;
}

export function Chat({ state, connected, onSend, onCancel }: Props) {
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  const run = state.runs.at(-1);
  const running = run?.status === "running";
  const live = run && running ? liveText(run) : null;
  const failure = run?.status === "failed" ? run.events.at(-1) : undefined;

  // biome-ignore lint/correctness/useExhaustiveDependencies: they trigger the scroll to the bottom
  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [state.messages.length, live?.text]);

  const submit = (event?: FormEvent) => {
    event?.preventDefault();
    if (running || !draft.trim()) return;
    if (onSend(draft.trim())) setDraft("");
  };

  return (
    <section className="chat">
      <div className="messages">
        {state.messages.length === 0 && (
          <p className="empty">Describe the video you want a script for.</p>
        )}
        {state.messages.map((message, index) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: messages are append-only and have no id
          <article key={index} className={`message ${message.role}`}>
            {message.content}
          </article>
        ))}
        {live && (
          <article className="message assistant live">
            <small>{live.agent} is working…</small>
            {live.text}
          </article>
        )}
        {state.script?.motion && !running && (
          <details className="message motion">
            <summary>Motion ideas</summary>
            {state.script.motion}
          </details>
        )}
        {failure?.type === "error" && <p className="error">{failure.message}</p>}
        {run?.status === "cancelled" && <p className="empty">Run cancelled.</p>}
        {run?.status === "interrupted" && <p className="empty">Run interrupted by a restart.</p>}
        <div ref={endRef} />
      </div>

      {state.notice && <p className="error">{state.notice}</p>}
      <form className="composer" onSubmit={submit}>
        <textarea
          value={draft}
          rows={3}
          placeholder={connected ? "Message punchup…" : "Connecting…"}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) submit(event);
          }}
        />
        {running ? (
          <button type="button" onClick={onCancel}>
            Stop
          </button>
        ) : (
          <button type="submit" className="primary" disabled={!connected || !draft.trim()}>
            Send
          </button>
        )}
      </form>
    </section>
  );
}
