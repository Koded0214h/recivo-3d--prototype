import pieces from "./phone.pieces.json";
import type { Part, Trade, Vec3, View } from "./types";

// Pieces, their names and where they sit all come from blender/phone.py (npm run models phone).
// Millimetres on the bench: x right, y up from the mat, z towards you.
const mm = (x: number, y: number, z: number): Vec3 => [x * 0.013, y * 0.013, z * 0.013];
const look = (from: Vec3, at: Vec3): View => ({ from, at });

/** Lying on the mat, face up. */
const FLAT: Vec3 = [-0.25, 0, 0];
/** The screen opens to the left, like a book. Same as SWING in blender/phone.py. */
const OPEN = -100 / 360;
/** A battery plug bent up off its socket. */
const UNPLUGGED: Vec3 = [0, 0.07, 0];

const extra: Record<string, Partial<Part>> = {
  // The old screen, in one go.
  oled_panel: { fixedTo: "display" },
  cover_glass: { fixedTo: "display" },
  screen_cable: { fixedTo: "display" },
  screen_cable_open: { passive: true, hidden: true },
  battery_plug: { fixedTo: "battery", hitSize: [0.26, 0.2, 0.2] },
  battery_tabs: { hitSize: [0.46, 0.18, 0.18], labelAt: [0, -0.16, 0.05] },
  conn_cover: { hitSize: [0.22, 0.36, 0.14] },
  // The spares.
  new_screen: { startTurn: FLAT },
  new_screen_cable: { passive: true, hidden: true, fixedTo: "new_screen" },
  new_battery: { startTurn: FLAT },
  new_battery_plug: { hitSize: [0.26, 0.2, 0.2], fixedTo: "new_battery", startTurn: UNPLUGGED },
  screen_lit: { passive: true, hidden: true },
  btn_power: { hitSize: [0.16, 0.34, 0.2], labelAt: [0.1, 0.24, 0] },
  screw_p1: { hitSize: [0.15, 0.15, 0.15], labelAt: [0, -0.1, 0] },
  screw_p2: { hitSize: [0.15, 0.15, 0.15], labelAt: [0, -0.1, 0] },
  charging_cable: { labelAt: [0, 0.14, 0] },
  back_glass: { fromBehind: true },
  flash: { fromBehind: true },
  // Far bigger than the rest, so don't step all the way back for a close-up.
  mat: { size: 3 },
  bench: { size: 3 },
};

const modelled = pieces.map((p) => ({ ...p, color: "", shape: { kind: "model" }, ...extra[p.id] }) as Part);
const home = Object.fromEntries(modelled.map((p) => [p.id, p.position]));
/** The screen's hinge edge when it's shut. The new one goes where the old one was. */
const SHUT: Vec3 = home.display;

/**
 * Where an open screen hangs, 4 mm forward so that it clears the stand (FORWARD in blender/phone.py).
 * Only marks the spot, so it's never drawn.
 */
const OPEN_SCREEN: Part = {
  id: "open_screen",
  label: "Open screen",
  shape: { kind: "box", size: [0.01, 0.01, 0.01] },
  color: "",
  passive: true,
  hidden: true,
  position: [SHUT[0], SHUT[1], SHUT[2] + 4 * 0.013],
  startTurn: [0, OPEN, 0],
};

const parts = [...modelled, OPEN_SCREEN];

/** A spot in the screw dish. */
const dish = (x: number, z: number, y = 3.8): Vec3 => mm(x, y, 80 + z);

const PHONE = look([1.5, 2.3, 4.5], [0.05, 1.25, 0.2]);
const POWER = look([2.3, 2.15, 2.5], [0.2, 1.55, 0]);
const UNDER = look([0.35, 0.22, 1.25], [0, 0.55, 0.04]);
const INSIDE = look([1.4, 2.1, 3.2], [-0.12, 1.45, 0.2]);
const CABLES = look([0.75, 1.95, 1.3], [-0.15, 1.65, 0.1]);
const LEFT = look([0.5, 3.1, 5], [-0.75, 0.95, 0.3]);
const RIGHT = look([1.3, 3.1, 5.1], [0.7, 0.95, 0.2]);
const TABS = look([0.6, 1.2, 2.3], [0.1, 0.78, 0.05]);

export const phone: Trade = {
  id: "phone_repair",
  slug: "phone",
  name: "Phone repair",
  job: "Cracked phone that won't turn on",
  complaint: "My phone fell, and now it won't come on.",
  fixed: "Phone fixed. New screen, new battery, and it turns on again.",
  model: "/models/phone.glb",
  place: "workshop",
  view: PHONE,
  apartView: look([0.4, 2.9, 9.9], [0, 1.4, 0.2]),
  parts,
  interactions: [
    {
      id: "inspect_phone",
      label: "Inspect the phone",
      type: "tap",
      target: "display",
      hint: "Start with the screen. Look at the glass, and at how it sits in the frame.",
      result: "The glass is smashed, and something inside is pushing the screen out of the frame.",
    },
    {
      id: "try_power",
      label: "Try to turn it on",
      type: "tap_hold",
      target: "btn_power",
      hint: "Hold the long button on the right side.",
      result: "Nothing. No picture and no buzz, so the power has failed too.",
      view: POWER,
    },
    {
      id: "remove_screw_1",
      label: "Take out the first bottom screw",
      type: "tap_hold",
      target: "screw_p1",
      hint: "Two tiny screws beside the charging port hold the screen in. Hold the left one to unscrew it.",
      result: "First screw is in the dish.",
      turns: { screw_p1: [0.5, 2, 0] },
      moves: { screw_p1: dish(-8, 5) },
      view: UNDER,
    },
    {
      id: "remove_screw_2",
      label: "Take out the second bottom screw",
      type: "tap_hold",
      target: "screw_p2",
      hint: "Now the one on the right.",
      result: "Both screws are out.",
      turns: { screw_p2: [0.5, 2, 0] },
      moves: { screw_p2: dish(-3, 8) },
      view: UNDER,
    },
    {
      id: "open_screen",
      label: "Open the screen",
      type: "tap_hold",
      target: "display",
      hint: "Hold the screen to swing it open like a book. It's still plugged in, so don't pull it off.",
      result: "There's the cause. The battery is burnt and has swollen up.",
      turns: { display: [0, OPEN, 0] },
      moves: { display: OPEN_SCREEN.position },
      hides: ["screen_cable"],
      shows: ["screen_cable_open"],
      view: INSIDE,
    },
    {
      id: "remove_cover",
      label: "Take off the connector cover",
      type: "tap_hold",
      target: "conn_cover",
      hint: "The small steel plate covers the plugs. Hold it to undo its three screws.",
      result: "You can reach the plugs now.",
      turns: {
        conn_cover: FLAT,
        screw_c1: [-0.25, 0, 2],
        screw_c2: [-0.25, 0, 2],
        screw_c3: [-0.25, 0, 2],
      },
      moves: {
        conn_cover: mm(-38, 0.6, 82),
        screw_c1: dish(4, -6, 2.8),
        screw_c2: dish(9, 0, 2.8),
        screw_c3: dish(3, 2, 2.8),
      },
      view: look([0.95, 1.95, 1.95], [-0.02, 1.55, 0.1]),
    },
    {
      id: "unplug_battery",
      label: "Unplug the battery",
      type: "tap",
      target: "battery_plug",
      hint: "Battery first, always. With it unplugged, nothing can short while you work.",
      result: "The power is cut. It's safe to go on.",
      turns: { battery_plug: UNPLUGGED },
      view: CABLES,
    },
    {
      id: "remove_screen",
      label: "Take the broken screen away",
      type: "drag",
      target: "display",
      hint: "Drag the screen off to the left. Its two cables unplug from the board.",
      result: "Broken screen is out of the way.",
      turns: { display: [-0.25, -OPEN, 0] },
      moves: { display: mm(-153, 0.2, 25) },
      shows: ["screen_cable"],
      hides: ["screen_cable_open"],
      lift: 0.2,
      view: LEFT,
    },
    {
      id: "pull_tabs",
      label: "Pull out the battery's glue strips",
      type: "drag",
      target: "battery_tabs",
      hint: "Never pry a swollen battery. Drag the strips at its bottom edge down and out instead.",
      result: "The glue has let go. The battery is loose.",
      turns: { battery_tabs: FLAT },
      moves: { battery_tabs: mm(42, 1.6, 86) },
      lift: 0.25,
      view: TABS,
    },
    {
      id: "remove_battery",
      label: "Lift out the swollen battery",
      type: "drag",
      target: "battery",
      hint: "Drag it out gently. Don't bend or squeeze it. It goes in the metal tray.",
      result: "Bad battery is in the metal tray, away from everything else.",
      turns: { battery: FLAT },
      moves: { battery: mm(-188, 3.4, 12) },
      lift: 0.35,
      view: LEFT,
    },
    {
      id: "fit_battery",
      label: "Fit the new battery",
      type: "drag",
      source: "new_battery",
      target: "battery",
      hint: "Drag the new battery from the right of the mat to the faded shape in the phone.",
      result: "New battery is in. Leave it unplugged for now.",
      lift: 0.35,
      view: RIGHT,
    },
    {
      id: "connect_screen",
      label: "Connect the new screen",
      type: "drag",
      source: "new_screen",
      target: "open_screen",
      hint: "Drag the new screen to the faded shape beside the phone. Its cables reach the board from there.",
      result: "Both screen cables are plugged in.",
      shows: ["screen_cable_open"],
      lift: 0.2,
      view: RIGHT,
    },
    {
      id: "plug_battery",
      label: "Plug in the new battery",
      type: "tap",
      target: "new_battery_plug",
      hint: "The battery goes in last, once everything else is connected.",
      result: "The phone has power again.",
      turns: { new_battery_plug: [0, -UNPLUGGED[1], 0] },
      view: CABLES,
    },
    {
      id: "refit_cover",
      label: "Put the connector cover back",
      type: "tap_hold",
      target: "conn_cover",
      hint: "Find the steel plate beside the screw dish. Hold it to screw it back over the plugs.",
      result: "Cover is on, so the plugs can't shake loose.",
      turns: {
        conn_cover: [0.25, 0, 0],
        screw_c1: [0.25, 0, -2],
        screw_c2: [0.25, 0, -2],
        screw_c3: [0.25, 0, -2],
      },
      moves: { conn_cover: "home", screw_c1: "home", screw_c2: "home", screw_c3: "home" },
      view: look([0.9, 2.2, 3.7], [-0.2, 0.95, 0.5]),
    },
    {
      id: "close_screen",
      label: "Close the screen",
      type: "tap_hold",
      target: "new_screen",
      hint: "Hold the new screen to swing it shut.",
      result: "It sits flat in the frame now.",
      turns: { new_screen: [0, -OPEN, 0] },
      moves: { new_screen: SHUT },
      shows: ["new_screen_cable"],
      hides: ["screen_cable_open"],
      view: INSIDE,
    },
    {
      id: "refit_screw_1",
      label: "Put back the first bottom screw",
      type: "tap_hold",
      target: "screw_p1",
      hint: "Hold a screw in the dish to put it back.",
      result: "First screw is tight.",
      turns: { screw_p1: [-0.5, -2, 0] },
      moves: { screw_p1: "home" },
      view: look([0.4, 1.1, 2.6], [0, 0.3, 0.6]),
    },
    {
      id: "refit_screw_2",
      label: "Put back the second bottom screw",
      type: "tap_hold",
      target: "screw_p2",
      hint: "Now the other one.",
      result: "The phone is sealed up again.",
      turns: { screw_p2: [-0.5, -2, 0] },
      moves: { screw_p2: "home" },
      view: look([0.4, 1.1, 2.6], [0, 0.3, 0.6]),
    },
    {
      id: "connect_charger",
      label: "Connect the charger",
      type: "drag",
      source: "charging_cable",
      target: "usb_port",
      hint: "A new battery comes nearly empty. Drag the cable to the port on the bottom edge.",
      result: "The phone is charging.",
      view: look([1.35, 1.2, 3.6], [0.45, 0.75, -0.1]),
    },
    {
      id: "power_on",
      label: "Turn it on",
      type: "tap_hold",
      target: "btn_power",
      hint: "Hold the power button on the right side again.",
      result: "It's alive. Clear picture, flat screen, healthy battery.",
      shows: ["screen_lit"],
      view: look([1.5, 1.95, 3.3], [0.1, 1.3, 0.05]),
    },
  ],
};
