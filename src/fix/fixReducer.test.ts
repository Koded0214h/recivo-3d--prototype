import { describe, expect, it } from "vitest";
import { trades } from "../trades";
import { plumbing } from "../trades/plumbing";
import { currentStep, fixReducer, initialState, partStates, partToUse, type FixState } from "./fixReducer";

const at = (done: number): FixState => ({ done, feedback: null });

describe("fixReducer", () => {
  it("advances on the right part and gesture", () => {
    const next = fixReducer(plumbing, at(0), { type: "act", gesture: "tap", part: "j_bend" });
    expect(next.done).toBe(1);
    expect(next.feedback?.kind).toBe("good");
  });

  it("hints, without advancing, on the wrong part", () => {
    const next = fixReducer(plumbing, at(0), { type: "act", gesture: "tap", part: "wall" });
    expect(next.done).toBe(0);
    expect(next.feedback).toMatchObject({ kind: "hint", text: expect.stringContaining("tiled wall") });
  });

  it("asks for a hold when a hold part is only tapped", () => {
    const next = fixReducer(plumbing, at(1), { type: "act", gesture: "tap", part: "hot_handle" });
    expect(next.done).toBe(1);
    expect(next.feedback?.text).toMatch(/hold/i);
  });

  it("does not advance on a missed drop", () => {
    expect(fixReducer(plumbing, at(3), { type: "missed" }).done).toBe(3);
  });

  it("resets, and ignores actions once the job is finished", () => {
    const finished = at(plumbing.interactions.length);
    expect(fixReducer(plumbing, finished, { type: "doStep" })).toBe(finished);
    expect(fixReducer(plumbing, finished, { type: "reset" })).toEqual(initialState);
  });
});

describe("partStates", () => {
  it("swaps the old trap for the new one", () => {
    const home = partStates(plumbing, 0).j_bend.position;
    const after = partStates(plumbing, 8);
    expect(after.new_j_bend.position).toEqual(home);
    expect(after.j_bend.position).not.toEqual(home);
  });

  it("ends with every nut and valve back where it started", () => {
    const start = partStates(plumbing, 0);
    const end = partStates(plumbing, 12);
    for (const id of ["slip_nut_1", "slip_nut_2", "washer_1", "washer_2", "hot_handle", "cold_handle"]) {
      expect(end[id]).toEqual(start[id]);
    }
  });

  it("shows and hides parts", () => {
    expect(partStates(plumbing, 0)).toMatchObject({ drip_1: { visible: true }, stream: { visible: false } });
    expect(partStates(plumbing, 13)).toMatchObject({ drip_1: { visible: false }, stream: { visible: true } });
  });
});

describe.each(trades)("$name config", (trade) => {
  const ids = trade.parts.map((p) => p.id);

  it("has unique ids and only refers to parts that exist", () => {
    expect(new Set(ids).size).toBe(ids.length);
    for (const s of trade.interactions) {
      const used = [
        s.target,
        ...(s.source ? [s.source] : []),
        ...(s.shows ?? []),
        ...(s.hides ?? []),
        ...Object.keys(s.moves ?? {}),
      ];
      for (const id of used) expect(ids).toContain(id);
      if (s.source) expect(s.type).toBe("drag");
    }
  });

  it("can be finished using parts that are visible and clickable", () => {
    let state = initialState;
    for (let step = currentStep(trade, state); step; step = currentStep(trade, state)) {
      const id = partToUse(step);
      expect(partStates(trade, state.done)[id].visible).toBe(true);
      expect(trade.parts.find((p) => p.id === id)?.passive).toBeFalsy();
      const next = fixReducer(trade, state, { type: "act", gesture: step.type, part: id });
      expect(next.done).toBe(state.done + 1);
      state = next;
    }
    expect(state.done).toBe(trade.interactions.length);
  });
});
