import { describe, expect, it } from "vitest";
import { trades } from "../trades";
import { phone } from "../trades/phone";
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

describe("phone job", () => {
  const after = (id: string) => partStates(phone, phone.interactions.findIndex((s) => s.id === id) + 1);
  const start = partStates(phone, 0);

  it("turns a spare to match the slot it goes in", () => {
    expect(start.new_screen.turns).not.toEqual([0, 0, 0]);
    expect(after("connect_screen").new_screen.turns).toEqual(after("open_screen").display.turns);
    expect(after("fit_battery").new_battery.turns).toEqual([0, 0, 0]);
  });

  it("ends with the new parts where the old ones were, and everything screwed back in", () => {
    const end = after("power_on");
    expect(end.new_screen).toEqual(start.display);
    expect(end.new_battery).toEqual(start.battery);
    for (const id of ["conn_cover", "screw_p1", "screw_p2", "screw_c1", "screw_c2", "screw_c3"]) {
      expect(end[id]).toEqual(start[id]);
    }
    expect(end.new_battery_plug.turns).toEqual(start.battery_plug.turns);
  });

  it("stays dark until the last step", () => {
    expect(after("try_power").screen_lit.visible).toBe(false);
    expect(after("connect_charger").screen_lit.visible).toBe(false);
    expect(after("power_on").screen_lit.visible).toBe(true);
  });

  it("cuts the power before the screen comes off, and restores it after the new one is on", () => {
    const order = phone.interactions.map((s) => s.id);
    expect(order.indexOf("unplug_battery")).toBeLessThan(order.indexOf("remove_screen"));
    expect(order.indexOf("connect_screen")).toBeLessThan(order.indexOf("plug_battery"));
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
        ...Object.keys(s.turns ?? {}),
      ];
      for (const id of used) expect(ids).toContain(id);
      if (s.source) expect(s.type).toBe("drag");
    }
    for (const p of trade.parts) if (p.fixedTo) expect(ids).toContain(p.fixedTo);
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
