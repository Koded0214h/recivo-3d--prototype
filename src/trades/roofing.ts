import pieces from "./roofing.pieces.json";
import type { Interaction, Part, Trade, Vec3, View } from "./types";

// Pieces, their names and where they sit all come from blender/roofing.py (npm run models).
// Distances below are in centimetres, like the Blender script: x right, y towards the back, z up.
const cm = (x: number, y: number, z: number): Vec3 => [x * 0.0125, z * 0.0125, -y * 0.0125];
const look = (from: Vec3, at: Vec3): View => ({ from: cm(...from), at: cm(...at) });

const PITCH = (22 * Math.PI) / 180;
/** Point on the front slope: `up` from the bottom edge, `lift` off the underside of the sheets. */
const onRoof = (x: number, up: number, lift: number) =>
  cm(x, -150 + up * Math.cos(PITCH) - lift * Math.sin(PITCH), 238 + up * Math.sin(PITCH) + lift * Math.cos(PITCH));

const DRIPS = ["drip_1", "drip_2", "drip_3", "drip_4"];
/** Hole to floor. */
const DROP = 3.38;

const extra: Record<string, Partial<Part>> = {
  puddle: { passive: true },
  rain: { passive: true, hidden: true, water: { kind: "rain", loop: 0.5 } },
  spill: { passive: true, hidden: true, water: { kind: "stream" } },
};
for (const id of DRIPS) extra[id] = { passive: true, water: { kind: "drip", distance: DROP } };

const ROWS = ["top", "middle", "bottom"] as const;
const CAP_SCREWS = [1, 2, 3, 4, 5, 6].map((n) => `cap_screw_${n}`);
const rowScrews = (row: string) => [1, 2, 3].map((n) => `screw_${row}_${n}`);
const rowWashers = (row: string) => [1, 2, 3].map((n) => `washer_${row}_${n}`);

// The middle of each row is the one you hold, so give it a bigger click area.
for (const id of [...ROWS.map((row) => `screw_${row}_2`), "cap_screw_2"]) {
  extra[id] = { hitSize: [0.16, 0.12, 0.16], labelAt: [0, 0.26, -0.12] };
}
extra.damaged_sheet = { labelAt: [0.1, 0.15, 0.45] };

const parts = pieces.map((p) => ({ ...p, color: "", shape: { kind: "model" }, ...extra[p.id] }) as Part);

// Screws lie down in the magnetic dish, side by side. Washers are stacked next to them.
const DISH = { x: -72, up: 58, lift: 4.8 };
const inDish = new Map<string, Vec3>();
[...CAP_SCREWS, ...ROWS.flatMap(rowScrews)].forEach((id, i) => {
  inDish.set(id, onRoof(DISH.x - 9 + (i % 8) * 2.2, DISH.up - 8 + Math.floor(i / 8) * 8.5, DISH.lift + 1.1));
});
ROWS.flatMap(rowWashers).forEach((id, i) => {
  inDish.set(id, onRoof(DISH.x + 9.6, DISH.up - 3 + Math.floor(i / 3) * 3, DISH.lift + 0.3 + (i % 3) * 0.4));
});

type Moves = Pick<Interaction, "moves" | "turns">;
/** Unscrew: each one spins, then ends up on its side in the dish. */
const undo = (screws: string[], washers: string[] = []): Moves => ({
  moves: Object.fromEntries([...screws, ...washers].map((id) => [id, inDish.get(id)!])),
  turns: Object.fromEntries(screws.map((id) => [id, [0.25, 3, 0]])),
});
const redo = (screws: string[], washers: string[] = []): Moves => ({
  moves: Object.fromEntries([...screws, ...washers].map((id) => [id, "home"])),
  turns: Object.fromEntries(screws.map((id) => [id, [-0.25, -3, 0]])),
});

const CAP = look([-40, -270, 440], [-32, -58, 278]);
const TOP = look([-28, -265, 405], [-26, -62, 274]);
const MIDDLE = look([-28, -270, 375], [-18, -80, 268]);
const BOTTOM = look([-28, -310, 345], [-18, -112, 250]);
const SWAP = look([60, -800, 520], [20, -165, 130]);

export const roofing: Trade = {
  id: "roofing_repair",
  slug: "roofing",
  name: "Roofing",
  job: "Leaking roof",
  complaint: "Rain comes into the room through the roof.",
  fixed: "Roof fixed. The room stays dry.",
  model: "/models/roof.glb",
  place: "yard",
  view: look([150, -640, 390], [0, -40, 170]),
  apartView: look([230, -860, 470], [0, -40, 215]),
  parts,
  interactions: [
    {
      id: "inspect_sheet",
      label: "Find the leak",
      type: "tap",
      target: "damaged_sheet",
      hint: "Follow the drips up from the floor to the sheet they come through.",
      result: "Found it. This sheet has rusted right through.",
    },
    {
      id: "undo_cap",
      label: "Unscrew the ridge cap",
      type: "tap_hold",
      target: "cap_screw_2",
      hint: "The ridge cap covers the top of the sheet. Hold its middle screw to undo it.",
      result: "Cap screws are out and safe in the dish.",
      ...undo(CAP_SCREWS),
      view: CAP,
    },
    {
      id: "lift_cap",
      label: "Lift off the ridge cap",
      type: "tap_hold",
      target: "ridge_cap_2",
      hint: "Hold the loose ridge cap to slide it out of the way.",
      result: "Now you can reach the top screws.",
      moves: { ridge_cap_2: cm(-122, 0, 306) },
      view: CAP,
    },
    {
      id: "undo_top",
      label: "Unscrew the top row",
      type: "tap_hold",
      target: "screw_top_2",
      hint: "Hold the middle screw in the top row of the rusted sheet.",
      result: "Top row is out.",
      ...undo(rowScrews("top"), rowWashers("top")),
      view: TOP,
    },
    {
      id: "undo_middle",
      label: "Unscrew the middle row",
      type: "tap_hold",
      target: "screw_middle_2",
      hint: "Now the middle row of the same sheet.",
      result: "Middle row is out.",
      ...undo(rowScrews("middle"), rowWashers("middle")),
      view: MIDDLE,
    },
    {
      id: "undo_bottom",
      label: "Unscrew the bottom row",
      type: "tap_hold",
      target: "screw_bottom_2",
      hint: "Last row, near the gutter.",
      result: "All nine screws are out. The sheet is loose.",
      ...undo(rowScrews("bottom"), rowWashers("bottom")),
      view: BOTTOM,
    },
    {
      id: "remove_sheet",
      label: "Pull off the rusted sheet",
      type: "drag",
      target: "damaged_sheet",
      hint: "Drag the rusted sheet off the roof.",
      result: "Old sheet is down. The timber under it is still good.",
      moves: { damaged_sheet: cm(-20, -305, 3) },
      turns: { damaged_sheet: [-22 / 360, 0, 0] },
      hides: DRIPS,
      view: SWAP,
    },
    {
      id: "fit_sheet",
      label: "Fit the new sheet",
      type: "drag",
      source: "new_sheet",
      target: "damaged_sheet",
      hint: "Drag the new sheet across to the gap in the roof.",
      result: "New sheet is in place. Its edges lap over the next sheets.",
      view: SWAP,
    },
    {
      id: "fix_bottom",
      label: "Screw down the bottom row",
      type: "tap_hold",
      target: "screw_bottom_2",
      hint: "Hold the marked screw in the dish to put the bottom row back.",
      result: "Bottom row is tight.",
      ...redo(rowScrews("bottom"), rowWashers("bottom")),
      view: BOTTOM,
    },
    {
      id: "fix_middle",
      label: "Screw down the middle row",
      type: "tap_hold",
      target: "screw_middle_2",
      hint: "Next marked screw in the dish. This one is for the middle row.",
      result: "Middle row is tight.",
      ...redo(rowScrews("middle"), rowWashers("middle")),
      view: MIDDLE,
    },
    {
      id: "fix_top",
      label: "Screw down the top row",
      type: "tap_hold",
      target: "screw_top_2",
      hint: "Hold the next marked screw in the dish for the top row.",
      result: "All nine screws are in, each with its rubber washer.",
      ...redo(rowScrews("top"), rowWashers("top")),
      view: TOP,
    },
    {
      id: "fit_cap",
      label: "Put the ridge cap back",
      type: "tap_hold",
      target: "ridge_cap_2",
      hint: "Hold the loose ridge cap to slide it back over the gap.",
      result: "Ridge is covered again.",
      moves: { ridge_cap_2: "home" },
      view: CAP,
    },
    {
      id: "fix_cap",
      label: "Screw down the ridge cap",
      type: "tap_hold",
      target: "cap_screw_2",
      hint: "Hold the marked screw in the dish to fix the cap down.",
      result: "Everything is screwed down.",
      ...redo(CAP_SCREWS),
      view: CAP,
    },
    {
      id: "water_test",
      label: "Test it in the rain",
      type: "tap",
      target: "new_sheet",
      hint: "Tap the new sheet to bring on the rain, then check the room.",
      result: "Rain runs into the gutter and the room stays dry.",
      shows: ["rain", "spill"],
      hides: ["puddle"],
      view: look([150, -640, 390], [0, -40, 170]),
    },
  ],
};
