import { useState } from "react";
import type { Run } from "../api/types";
import { buildGraph, type GraphNode } from "./runGraphModel";

const ROW = 36;
const LANE = 18;
const COLORS = ["grey", "blue", "accent", "pink", "cyan", "success", "coral"].map(
  (name) => `var(--${name})`,
);

const x = (lane: number) => 12 + lane * LANE;
const y = (row: number) => ROW / 2 + row * ROW;

function edge(from: GraphNode, to: GraphNode, row: number) {
  const [x1, y1, x2, y2] = [x(from.lane), y(row - 1), x(to.lane), y(row)];
  const middle = (y1 + y2) / 2;
  return `M ${x1} ${y1} C ${x1} ${middle}, ${x2} ${middle}, ${x2} ${y2}`;
}

export function RunGraph({ runs }: { runs: Run[] }) {
  const [picked, setPicked] = useState<number | null>(null);
  const [openKey, setOpenKey] = useState<string | null>(null);
  const run = runs.find((item) => item.id === picked) ?? runs.at(-1);

  if (!run) {
    return (
      <aside className="graph">
        <h2>Workflow</h2>
        <p className="empty">Agents and tools appear here as they run.</p>
      </aside>
    );
  }

  const { lanes, nodes } = buildGraph(run);
  const width = x(lanes.length - 1) + 12;
  const open = nodes.find((node) => node.key === openKey);

  return (
    <aside className="graph">
      <h2>Workflow</h2>
      {runs.length > 1 && (
        <select value={run.id} onChange={(event) => setPicked(Number(event.target.value))}>
          {runs.map((item, index) => (
            <option key={item.id} value={item.id}>
              Run {index + 1} · {item.status}
            </option>
          ))}
        </select>
      )}
      <div className="graph-body">
        <svg width={width} height={nodes.length * ROW} aria-hidden="true">
          {nodes.slice(1).map((node, index) => (
            <path
              key={node.key}
              d={edge(nodes[index], node, index + 1)}
              style={{ stroke: COLORS[(node.lane || nodes[index].lane) % COLORS.length] }}
              strokeWidth="2"
              fill="none"
            />
          ))}
          {nodes.map((node, row) => (
            <circle
              key={node.key}
              className={node.state}
              cx={x(node.lane)}
              cy={y(row)}
              r="5"
              style={{
                fill:
                  node.state === "rejected" ? "var(--danger)" : COLORS[node.lane % COLORS.length],
              }}
            />
          ))}
        </svg>
        <ul>
          {nodes.map((node) => (
            <li key={node.key} style={{ height: ROW }}>
              <button
                type="button"
                className={node.key === openKey ? "item selected" : "item"}
                onClick={() => setOpenKey(node.key === openKey ? null : node.key)}
              >
                {node.label}
                <span className="state">
                  {node.state === "done" || node.lane === 0 ? "" : node.state}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
      {open?.detail && <pre className="detail">{open.detail}</pre>}
    </aside>
  );
}
