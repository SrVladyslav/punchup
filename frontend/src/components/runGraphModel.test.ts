import { describe, expect, it } from "vitest";
import type { Run } from "../api/types";
import { buildGraph } from "./runGraphModel";

const started = {
  run_id: 1,
  type: "agent_started",
  agent: "writer",
  step_id: "a",
  round: 0,
} as const;

describe("buildGraph", () => {
  it("gives each agent its own lane and marks a rejected step", () => {
    const run: Run = {
      id: 1,
      status: "running",
      events: [
        { run_id: 1, type: "run_started", message: "tea" },
        started,
        { run_id: 1, type: "review", step_id: "a", approved: false, feedback: "Tighten" },
      ],
    };

    const graph = buildGraph(run);

    expect(graph.lanes).toEqual(["run", "writer"]);
    expect(graph.nodes[1]).toMatchObject({ lane: 1, state: "rejected", detail: "Tighten" });
  });

  it("stops unfinished steps once the run is over", () => {
    const graph = buildGraph({ id: 1, status: "interrupted", events: [started] });

    expect(graph.nodes[0].state).toBe("stopped");
  });
});
