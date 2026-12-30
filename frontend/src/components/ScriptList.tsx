import type { ScriptSummary } from "../api/types";

interface Props {
  scripts: ScriptSummary[];
  selected: number | null;
  onSelect: (id: number) => void;
  onNew: () => void;
}

export function ScriptList({ scripts, selected, onSelect, onNew }: Props) {
  return (
    <aside className="sidebar">
      <button type="button" className="primary" onClick={onNew}>
        + New script
      </button>
      <ul>
        {scripts.map((script) => (
          <li key={script.id}>
            <button
              type="button"
              className={script.id === selected ? "item selected" : "item"}
              onClick={() => onSelect(script.id)}
              title={script.title}
            >
              {script.title}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}
