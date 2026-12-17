import pieces from "./plumbing.pieces.json";
import type { Part, Trade, Vec3, View } from "./types";

// Pieces, their names and where they sit all come from blender/plumbing.py (npm run models).
// Distances below are in centimetres, like the Blender script: x right, y towards the wall, z up.
const cm = (x: number, y: number, z: number): Vec3 => [x * 0.025, z * 0.025, -y * 0.025];
const look = (from: Vec3, at: Vec3): View => ({ from: cm(...from), at: cm(...at) });

const extra: Record<string, Partial<Part>> = {
  hot_handle: { hitSize: [0.16, 0.16, 0.12] },
  cold_handle: { hitSize: [0.16, 0.16, 0.12] },
  faucet_handle: { hitSize: [0.3, 0.4, 0.2] },
  slip_nut_1: { hitSize: [0.2, 0.12, 0.2] },
  slip_nut_2: { hitSize: [0.2, 0.12, 0.2] },
  puddle: { passive: true },
  drip_1: { passive: true, water: { kind: "drip", distance: 0.53 } },
  drip_2: { passive: true, water: { kind: "drip", distance: 0.53 } },
  drip_3: { passive: true, water: { kind: "drip", distance: 0.53 } },
  stream: { passive: true, hidden: true, water: { kind: "stream" } },
  // 10 cm of water in the basin, 5 cm in the bucket.
  sink_water: { passive: true, hidden: true, water: { kind: "fill", rise: 0.25, seconds: 9, from: 0.953 } },
  pour_1: { passive: true, hidden: true, water: { kind: "stream", seconds: 2.4 } },
  pour_2: { passive: true, hidden: true, water: { kind: "stream", seconds: 1.5 } },
  bucket_water: { passive: true, hidden: true, water: { kind: "fill", rise: 0.125, seconds: 2.6, from: 0.92 } },
};

const parts = pieces.map((p) => ({ ...p, color: "", shape: { kind: "model" }, ...extra[p.id] }) as Part);
const home = Object.fromEntries(parts.map((p) => [p.id, p.position]));
const shift = (id: string, x: number, y: number, z: number): Vec3 => {
  const d = cm(x, y, z);
  return [home[id][0] + d[0], home[id][1] + d[1], home[id][2] + d[2]];
};

const HOT = look([-34, -58, 60], [-19, 15, 48]);
const COLD = look([40, -58, 60], [26, 15, 48]);
const NUT_1 = look([-14, -66, 56], [1, -3, 46]);
const NUT_2 = look([24, -66, 54], [8, -3, 44]);

/** High enough to see into the bucket. */
const TRAP_OUT = look([6, -122, 82], [-3, -10, 33]);

export const plumbing: Trade = {
  id: "plumbing_repair",
  slug: "plumbing",
  name: "Plumbing",
  job: "Leaking kitchen sink",
  complaint: "Water keeps dripping under my kitchen sink.",
  fixed: "Sink fixed. No more leak.",
  model: "/models/sink.glb",
  place: "kitchen",
  view: look([30, -185, 104], [3, 0, 62]),
  apartView: look([52, -262, 104], [7, -22, 64]),
  parts,
  interactions: [
    {
      id: "inspect_trap",
      label: "Inspect the trap",
      type: "tap",
      target: "j_bend",
      hint: "Follow the drips up to the U-shaped pipe under the sink.",
      result: "Found it. There's a crack in the trap.",
    },
    {
      id: "close_hot",
      label: "Close the hot water valve",
      type: "tap_hold",
      target: "hot_handle",
      hint: "Shut off the water before you open any pipe. Start with the red valve.",
      result: "Hot water is off.",
      turns: { hot_handle: [0, 0, -1.25], hot_handle_screw: [0, 0, -1.25] },
      view: HOT,
    },
    {
      id: "close_cold",
      label: "Close the cold water valve",
      type: "tap_hold",
      target: "cold_handle",
      hint: "Now the blue one.",
      result: "All the water is off.",
      turns: { cold_handle: [0, 0, -1.25], cold_handle_screw: [0, 0, -1.25] },
      hides: ["drip_1", "drip_2", "drip_3"],
      view: COLD,
    },
    {
      id: "place_bucket",
      label: "Put a bucket under the trap",
      type: "drag",
      source: "bucket",
      target: "puddle",
      hint: "The trap is still full of water. Drag the bucket under it.",
      result: "Bucket is ready to catch the water.",
      view: look([34, -185, 96], [16, -18, 36]),
    },
    {
      id: "loosen_nut_1",
      label: "Loosen the first slip nut",
      type: "tap_hold",
      target: "slip_nut_1",
      hint: "Hold the white nut at the top of the trap to unscrew it.",
      result: "First nut is loose.",
      turns: { slip_nut_1: [0, 2, 0] },
      moves: { slip_nut_1: shift("slip_nut_1", 0, 0, 5), washer_1: shift("washer_1", 0, 0, 3) },
      view: NUT_1,
    },
    {
      id: "loosen_nut_2",
      label: "Loosen the second slip nut",
      type: "tap_hold",
      target: "slip_nut_2",
      hint: "Now the nut on the other side of the trap.",
      result: "Both nuts are loose.",
      turns: { slip_nut_2: [0, 2, 0] },
      moves: { slip_nut_2: shift("slip_nut_2", 0, 0, 3.4), washer_2: shift("washer_2", 0, 0, 2.2) },
      view: NUT_2,
    },
    {
      id: "remove_trap",
      label: "Pull out the cracked trap",
      type: "drag",
      target: "j_bend",
      hint: "Drag the cracked trap down and out from under the sink.",
      result: "Old trap is out, and the bucket caught the water.",
      moves: { j_bend: cm(-38, -56, 6.4) },
      shows: ["pour_1", "pour_2", "bucket_water"],
      view: TRAP_OUT,
    },
    {
      id: "fit_trap",
      label: "Fit the new trap",
      type: "drag",
      source: "new_j_bend",
      target: "j_bend",
      hint: "Drag the new trap across to the faded shape under the sink.",
      result: "New trap is in place.",
      hides: ["pour_1", "pour_2"],
      view: TRAP_OUT,
    },
    {
      id: "tighten_nut_1",
      label: "Tighten the first slip nut",
      type: "tap_hold",
      target: "slip_nut_1",
      hint: "Hold the nut to screw it back down onto the new trap.",
      result: "First nut is tight.",
      turns: { slip_nut_1: [0, -2, 0] },
      moves: { slip_nut_1: "home", washer_1: "home" },
      view: NUT_1,
    },
    {
      id: "tighten_nut_2",
      label: "Tighten the second slip nut",
      type: "tap_hold",
      target: "slip_nut_2",
      hint: "Same again on the other side.",
      result: "Both joints are tight.",
      turns: { slip_nut_2: [0, -2, 0] },
      moves: { slip_nut_2: "home", washer_2: "home" },
      view: NUT_2,
    },
    {
      id: "open_cold",
      label: "Open the cold water valve",
      type: "tap_hold",
      target: "cold_handle",
      hint: "Turn the water back on at the blue valve.",
      result: "Cold water is back on.",
      turns: { cold_handle: [0, 0, 1.25], cold_handle_screw: [0, 0, 1.25] },
      view: COLD,
    },
    {
      id: "open_hot",
      label: "Open the hot water valve",
      type: "tap_hold",
      target: "hot_handle",
      hint: "Now the red valve.",
      result: "Hot water is back on.",
      turns: { hot_handle: [0, 0, 1.25], hot_handle_screw: [0, 0, 1.25] },
      view: HOT,
    },
    {
      id: "test_sink",
      label: "Run the tap",
      type: "tap",
      target: "faucet_handle",
      hint: "Lift the lever, then watch the new trap for drips.",
      result: "The sink fills up and the trap stays dry.",
      turns: { faucet_handle: [0.07, 0, 0], faucet_handle_screw: [0.07, 0, 0] },
      shows: ["stream", "sink_water"],
      hides: ["puddle"],
      view: look([38, -128, 142], [4, 0, 80]),
    },
  ],
};
