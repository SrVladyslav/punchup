import type { Run } from "../api/types";

export interface GraphNode {
  key: string;
  lane: number;
  label: string;
  detail: string;
  state: "running" | "done" | "rejected" | "stopped";
}

export interface Graph {
  lanes: string[];
  nodes: GraphNode[];
}

/** One lane per agent, one node per step or tool call, in the order they happened. */
export function buildGraph(run: Run): Graph {
  const lanes = ["run"];
  const nodes: GraphNode[] = [];
  const steps = new Map<string, GraphNode>();
  const laneOf = (agent: string) => {
    if (!lanes.includes(agent)) lanes.push(agent);
    return lanes.indexOf(agent);
  };
  const push = (node: Omit<GraphNode, "key">) => {
    const added = { ...node, key: `${run.id}-${nodes.length}` };
    nodes.push(added);
    return added;
  };

  for (const event of run.events) {
    switch (event.type) {
      case "run_started":
        push({ lane: 0, label: "request", detail: event.message, state: "done" });
        break;
      case "agent_started": {
        const label = event.round ? `${event.agent} · revision ${event.round}` : event.agent;
        const node = push({ lane: laneOf(event.agent), label, detail: "", state: "running" });
        steps.set(event.step_id, node);
        break;
      }
      case "tool_use":
        push({
          lane: laneOf(event.agent),
          label: `tool: ${event.name}`,
          detail: "",
          state: "done",
        });
        break;
      case "agent_finished": {
        const node = steps.get(event.step_id);
        if (node) Object.assign(node, { state: "done", detail: event.output });
        break;
      }
      case "review": {
        const node = steps.get(event.step_id);
        if (node && !event.approved) {
          Object.assign(node, { state: "rejected", detail: event.feedback });
        } else if (node) {
          node.detail = "Approved";
        }
        break;
      }
      case "run_finished":
        push({
          lane: 0,
          label: event.approved ? "script ready" : "script ready, not approved",
          detail: `${event.revisions} revision(s)`,
          state: event.approved ? "done" : "rejected",
        });
        break;
      case "cancelled":
      case "error":
        push({
          lane: 0,
          label: event.type === "error" ? "failed" : "cancelled",
          detail: event.type === "error" ? event.message : "",
          state: "stopped",
        });
        break;
    }
  }
  if (run.status !== "running") {
    for (const node of nodes) if (node.state === "running") node.state = "stopped";
  }
  return { lanes, nodes };
}
