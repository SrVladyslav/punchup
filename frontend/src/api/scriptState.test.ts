import { describe, expect, it } from "vitest";
import { emptyState, reduce, type ScriptState } from "./scriptState";

const loaded: ScriptState = {
  ...emptyState,
  script: { id: 1, title: "Tea", content: "", motion: "" },
};

describe("reduce", () => {
  it("adds the run and the user message when a run starts", () => {
    const state = reduce(loaded, { run_id: 7, type: "run_started", message: "A video about tea" });

    expect(state.runs).toMatchObject([{ id: 7, status: "running" }]);
    expect(state.messages).toEqual([{ role: "user", content: "A video about tea" }]);
  });

  it("completes the run and stores the script", () => {
    const state = reduce(loaded, {
      run_id: 7,
      type: "run_finished",
      script: "draft",
      motion: "zoom",
      approved: true,
      revisions: 0,
    });

    expect(state.runs[0].status).toBe("completed");
    expect(state.script).toMatchObject({ content: "draft", motion: "zoom" });
  });

  it("keeps the runs when a message is rejected", () => {
    const running = reduce(loaded, { run_id: 7, type: "run_started", message: "tea" });
    const state = reduce(running, { type: "rejected", message: "A run is already active" });

    expect(state.notice).toBe("A run is already active");
    expect(state.runs).toBe(running.runs);
  });

  it("empties the state when the script is closed", () => {
    expect(reduce(loaded, null)).toBe(emptyState);
  });
});
