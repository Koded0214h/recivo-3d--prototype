export type Vec3 = [number, number, number];

/** Placeholder geometry. Goes away once real models are in. */
export type Shape =
  | { kind: "box"; size: Vec3 }
  | { kind: "cylinder"; radius: number; length: number }
  | { kind: "tube"; points: Vec3[]; radius: number }
  /** Open-topped box, e.g. a sink basin. */
  | { kind: "tray"; size: Vec3 }
  /** Several small upright cylinders treated as one part, e.g. screws. */
  | { kind: "rods"; points: Vec3[]; radius: number; length: number };

export type Part = {
  /** Also the object name to use in Blender later. */
  id: string;
  label: string;
  shape: Shape;
  position: Vec3;
  rotation?: Vec3;
  color: string;
  opacity?: number;
  /** Shown in the fault colour. */
  faulty?: boolean;
  /** Not drawn until a step `shows` it. */
  hidden?: boolean;
  /** Visual only: can't be clicked (water, rain, a lit screen). */
  passive?: boolean;
  /** Bigger invisible click area, used only while this part is the target. */
  hitSize?: Vec3;
  /** Where the floating label sits, relative to the part. */
  labelAt?: Vec3;
};

/** First five fields match Recivo's own scene format. */
export type Interaction = {
  id: string;
  label: string;
  type: "tap" | "tap_hold" | "drag";
  target: string;
  /** For drag steps: the part being dragged onto `target`. */
  source?: string;

  hint: string;
  /** Said once the step is done. */
  result: string;
  shows?: string[];
  hides?: string[];
  /** Where parts go after this step. "home" puts one back where it started. */
  moves?: Record<string, Vec3 | "home">;
  /** Camera position to move to when this step begins. */
  view?: Vec3;
};

export type Trade = {
  /** Trade id used by Recivo. */
  id: string;
  /** URL path. */
  slug: string;
  name: string;
  job: string;
  complaint: string;
  fixed: string;
  camera: Vec3;
  lookAt: Vec3;
  parts: Part[];
  interactions: Interaction[];
};
