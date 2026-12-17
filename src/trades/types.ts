export type Vec3 = [number, number, number];

export type Shape =
  /** A real piece: the object with the same name as the part id in the trade's model file. */
  | { kind: "model" }
  // The rest are placeholders, for trades that have no model yet.
  | { kind: "box"; size: Vec3 }
  | { kind: "cylinder"; radius: number; length: number }
  | { kind: "tube"; points: Vec3[]; radius: number }
  /** Open-topped box, e.g. a sink basin. */
  | { kind: "tray"; size: Vec3 }
  /** Several small upright cylinders treated as one part, e.g. screws. */
  | { kind: "rods"; points: Vec3[]; radius: number; length: number };

export type Part = {
  /** Also the object name in the Blender model. */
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
  /** One line on what the part is for. */
  about?: string;
  /** Heading in the parts list. */
  group?: string;
  /** Middle of the part, relative to its position. The camera looks here when the part is picked. */
  centre?: Vec3;
  /** Longest side. */
  size?: number;
  /** Its close-up is taken from behind, e.g. the back of a phone. */
  fromBehind?: boolean;
  /** How far the part moves in the pulled-apart view. */
  apart?: Vec3;
  /** Moves and turns along with this part until the job is pulled apart, e.g. the glass on a screen. */
  fixedTo?: string;
  /** How it's turned to begin with, in full turns around x, y, z. For spares lying on the bench. */
  startTurn?: Vec3;
  /** How water moves once it shows. */
  water?:
    /** One drop falling this far, over and over. */
    | { kind: "drip"; distance: number }
    /** Runs down from the part's position. Stops after `seconds`, if given. */
    | { kind: "stream"; seconds?: number }
    /** A water top that rises, and widens to its full size from `from` (0 to 1). */
    | { kind: "fill"; rise: number; seconds: number; from: number }
    /** Falls forever. The streaks repeat every `loop`, so starting again doesn't show. */
    | { kind: "rain"; loop: number };
};

export type View = { from: Vec3; at: Vec3 };

/** First five fields match Recivo's own scene format. */
export type Interaction = {
  id: string;
  label: string;
  type: "tap" | "tap_hold" | "drag";
  target: string;
  /** For drag steps: the part being dragged onto `target`. Without it, `target` itself is pulled out. */
  source?: string;

  /** For drag steps: how far the part comes towards the camera on the way, to clear what's around it. */
  lift?: number;

  hint: string;
  /** Said once the step is done. */
  result: string;
  shows?: string[];
  hides?: string[];
  /** Where parts go after this step. "home" puts one back where it started. */
  moves?: Record<string, Vec3 | "home">;
  /** Adds to a part's rotation, in full turns around x, y, z. For nuts, screws and handles. */
  turns?: Record<string, Vec3>;
  /** Where the camera moves when this step begins. */
  view?: View;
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
  view: View;
  /** Model file. Without one, parts are drawn as placeholder shapes. */
  model?: string;
  /** Where the job is: sets the light, and what is around the model. */
  place?: "kitchen" | "workshop" | "yard";
  /** Camera for the pulled-apart view. Trades without it don't offer that view. */
  apartView?: View;
  parts: Part[];
  interactions: Interaction[];
};
