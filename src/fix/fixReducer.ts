import type { Interaction, Trade, Vec3 } from "../trades/types";

export type Feedback = { kind: "good" | "hint"; text: string };

/** Steps run in order, so how many are done is all we need to store. */
export type FixState = { done: number; feedback: Feedback | null };

export type FixAction =
  /** The user did something to a part on the stage. */
  | { type: "act"; gesture: Interaction["type"]; part: string }
  /** A dragged part was dropped away from its slot. */
  | { type: "missed" }
  /** The user pressed the button in the step list. */
  | { type: "doStep" }
  | { type: "reset" };

export const initialState: FixState = { done: 0, feedback: null };

export const currentStep = (trade: Trade, state: FixState): Interaction | undefined => trade.interactions[state.done];

/** The part the user has to touch for a step. */
export const partToUse = (step: Interaction) => step.source ?? step.target;

const hint = (state: FixState, text: string): FixState => ({ ...state, feedback: { kind: "hint", text } });

export function fixReducer(trade: Trade, state: FixState, action: FixAction): FixState {
  if (action.type === "reset") return initialState;

  const step = currentStep(trade, state);
  if (!step) return state;

  const finish = (): FixState => ({ done: state.done + 1, feedback: { kind: "good", text: step.result } });

  switch (action.type) {
    case "doStep":
      return finish();
    case "missed":
      return hint(
        state,
        step.source ? "Not quite. Drop it on the faded blue shape." : "Keep going. Pull it right out.",
      );
    case "act": {
      if (action.part !== partToUse(step)) {
        const label = trade.parts.find((p) => p.id === action.part)?.label;
        return hint(state, `${label ? `That's the ${label.toLowerCase()}. ` : ""}${step.hint}`);
      }
      if (action.gesture === step.type) return finish();
      return hint(state, step.type === "tap_hold" ? "Right part. Press and hold it." : step.hint);
    }
  }
}

const NO_TURN: Vec3 = [0, 0, 0];

export type PartState = { position: Vec3; visible: boolean; turns: Vec3 };

/** Where every part is, and whether it shows, after the steps done so far. */
export function partStates(trade: Trade, done: number): Record<string, PartState> {
  const home = Object.fromEntries(trade.parts.map((p) => [p.id, p.position]));
  const startTurn = Object.fromEntries(trade.parts.map((p) => [p.id, p.startTurn ?? NO_TURN]));
  const states = Object.fromEntries(
    trade.parts.map((p): [string, PartState] => [
      p.id,
      { position: p.position, visible: !p.hidden, turns: startTurn[p.id] },
    ]),
  );
  for (const step of trade.interactions.slice(0, done)) {
    if (step.source) {
      states[step.source].position = home[step.target];
      states[step.source].turns = startTurn[step.target];
    }
    for (const [id, to] of Object.entries(step.moves ?? {})) states[id].position = to === "home" ? home[id] : to;
    for (const [id, by] of Object.entries(step.turns ?? {})) {
      states[id].turns = states[id].turns.map((t, i) => t + by[i]) as Vec3;
    }
    for (const id of step.shows ?? []) states[id].visible = true;
    for (const id of step.hides ?? []) states[id].visible = false;
  }
  return states;
}
