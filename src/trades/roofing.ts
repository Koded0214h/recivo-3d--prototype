import type { Shape, Trade, Vec3 } from "./types";

const PITCH = 0.42;

/** Turns a spot on the roof into a 3D position: x across, z down the slope, lift above it. */
const onRoof = (x: number, z: number, lift: number): Vec3 => [
  x,
  1.5 + lift * Math.cos(PITCH) - z * Math.sin(PITCH),
  lift * Math.sin(PITCH) + z * Math.cos(PITCH),
];
const tilt: Vec3 = [PITCH, 0, 0];

const sheet: Shape = { kind: "box", size: [0.9, 0.04, 2.1] };
const SHEET = "#7f93ab";
const WOOD = "#c9a67c";

export const roofing: Trade = {
  id: "roofing_repair",
  slug: "roofing",
  name: "Roofing",
  job: "Damaged roof sheet",
  complaint: "Rain comes into the room through the roof.",
  fixed: "Roof fixed. The room stays dry.",
  view: { from: [2.2, 3.9, 6.2], at: [0.1, 0.95, 0.5] },
  parts: [
    {
      id: "house",
      label: "House wall",
      color: "#e3e8ee",
      position: [0, 0.45, -0.1],
      shape: { kind: "box", size: [2.5, 0.9, 1.4] },
    },
    ...[-1.3, -0.45, 0.45, 1.3].map((x, i) => ({
      id: `rafter_${i + 1}`,
      label: "Rafter",
      color: WOOD,
      position: onRoof(x, 0, -0.14),
      rotation: tilt,
      shape: { kind: "box", size: [0.09, 0.14, 2.1] } as Shape,
    })),
    ...[-0.8, 0, 0.8].map((z, i) => ({
      id: `batten_${i + 1}`,
      label: "Batten",
      color: WOOD,
      position: onRoof(0, z, -0.045),
      rotation: tilt,
      shape: { kind: "box", size: [2.75, 0.05, 0.09] } as Shape,
    })),
    {
      id: "sheet_left",
      label: "Good sheet",
      color: SHEET,
      position: onRoof(-0.92, 0, 0),
      rotation: tilt,
      shape: sheet,
    },
    {
      id: "sheet_right",
      label: "Good sheet",
      color: SHEET,
      position: onRoof(0.92, 0, 0),
      rotation: tilt,
      shape: sheet,
    },
    {
      id: "damaged_sheet",
      label: "Damaged sheet",
      color: SHEET,
      faulty: true,
      position: onRoof(0, 0, 0),
      rotation: tilt,
      shape: sheet,
      labelAt: [0, 0.3, 0],
    },
    {
      id: "screws",
      label: "Roof screws",
      color: "#16202e",
      position: onRoof(0, 0, 0.045),
      rotation: tilt,
      hitSize: [0.9, 0.12, 1.8],
      labelAt: [0, 0.35, 0],
      shape: {
        kind: "rods",
        radius: 0.035,
        length: 0.05,
        points: [
          [-0.35, 0, -0.8],
          [0.35, 0, -0.8],
          [-0.35, 0, 0],
          [0.35, 0, 0],
          [-0.35, 0, 0.8],
          [0.35, 0, 0.8],
        ],
      },
    },
    {
      id: "new_sheet",
      label: "New sheet",
      color: "#9fb2c8",
      position: [2.1, 0.5, 0.9],
      rotation: tilt,
      shape: sheet,
      labelAt: [0, 0.3, 0],
    },
    {
      id: "rain",
      label: "Rain",
      color: "#5aa9e6",
      opacity: 0.65,
      passive: true,
      hidden: true,
      position: [0, 2.6, 0],
      shape: {
        kind: "rods",
        radius: 0.01,
        length: 0.22,
        points: Array.from({ length: 28 }, (_, i): Vec3 => [
          ((i * 0.37) % 2.6) - 1.3,
          ((i * 0.53) % 1.1) - 0.3,
          ((i * 0.71) % 1.8) - 0.9,
        ]),
      },
    },
  ],
  interactions: [
    {
      id: "inspect_sheet",
      label: "Inspect the sheet",
      type: "tap",
      target: "damaged_sheet",
      hint: "Look for the sheet that is letting water through.",
      result: "Found it. The middle sheet is damaged.",
    },
    {
      id: "remove_screws",
      label: "Remove the screws",
      type: "tap_hold",
      target: "screws",
      moves: { screws: [0, 0.06, 2.3] },
      hint: "Hold the screws on the middle sheet to undo them.",
      result: "Screws are out and set aside.",
    },
    {
      id: "lift_sheet",
      label: "Lift off the sheet",
      type: "tap_hold",
      target: "damaged_sheet",
      moves: { damaged_sheet: [-2.1, 0.5, 0.9] },
      hint: "Hold the damaged sheet to lift it off.",
      result: "Old sheet is off.",
    },
    {
      id: "fit_sheet",
      label: "Fit the new sheet",
      type: "drag",
      source: "new_sheet",
      target: "damaged_sheet",
      hint: "Drag the new sheet up to the gap in the roof.",
      result: "New sheet is in place.",
    },
    {
      id: "fix_screws",
      label: "Fix the screws",
      type: "tap_hold",
      target: "screws",
      moves: { screws: "home" },
      hint: "Hold the screws in front of the house to fix them back in.",
      result: "Sheet is screwed down.",
    },
    {
      id: "water_test",
      label: "Test with water",
      type: "tap",
      target: "new_sheet",
      shows: ["rain"],
      hint: "Tap the new sheet to pour water over it.",
      result: "Water runs off and nothing gets in.",
    },
  ],
};
