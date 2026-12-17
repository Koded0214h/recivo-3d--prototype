import { CameraControls, CameraControlsImpl, Environment } from "@react-three/drei";
import { Canvas, useThree } from "@react-three/fiber";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { ACESFilmicToneMapping, NoToneMapping } from "three";
import { partStates, partToUse, type FixAction } from "../fix/fixReducer";
import type { Interaction, Part as PartData, Trade, Vec3, View } from "../trades/types";
import { GROUND } from "./colors";
import { Kitchen } from "./Kitchen";
import { ModelProvider } from "./Model";
import { Part } from "./Part";
import { LabelTracker, PartLabel } from "./PartLabel";
import { PartShape } from "./PartShape";
import { Workshop } from "./Workshop";

const { ACTION } = CameraControlsImpl;
const GESTURE = { tap: "Tap", tap_hold: "Hold", drag: "Drag" };
const gesture = (step: Interaction) => (step.type === "drag" && !step.source ? "Pull out" : GESTURE[step.type]);
const NONE: Vec3 = [0, 0, 0];

type Props = {
  trade: Trade;
  done: number;
  dispatch: (action: FixAction) => void;
  /** Pulled-apart view: pieces are spread out, and tapping one picks it. */
  apart: boolean;
  picked: string | null;
  onPick: (id: string) => void;
  /** Called once the model is loaded and about to show. */
  onReady: () => void;
};

const add = (a: Vec3, b: Vec3): Vec3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];

/** Close-up of one piece, from the side it moved out to. Tilted pieces are seen from higher up. */
function closeUp(part: PartData): View {
  const at = add(add(part.position, part.apart ?? NONE), part.centre ?? NONE);
  const distance = 0.5 + (part.size ?? 1) * 1.9;
  const tilt = part.rotation?.[0] ?? 0;
  const side = (part.apart?.[0] ?? 0) < 0 ? -0.3 : 0.3;
  const front = part.fromBehind || tilt < 0 ? -0.93 : 0.93;
  return { from: add(at, [distance * side, distance * (tilt ? 0.5 : 0.22), distance * front]), at };
}

export function Stage({ trade, done, dispatch, apart, picked, onPick, onReady }: Props) {
  const [reducedMotion] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [holding, setHolding] = useState(false);
  const label = useRef<HTMLDivElement>(null);
  const states = useMemo(() => partStates(trade, done), [trade, done]);

  const step = apart ? undefined : trade.interactions[done];
  const source = step?.source && trade.parts.find((p) => p.id === step.source);
  const target = step?.type === "drag" && trade.parts.find((p) => p.id === step.target);
  // A new part goes to its target's original place, even if the old part has since been moved away.
  const slotTurn = (target && target.startTurn) || NONE;
  const slot = target ? (step?.source ? target.position : states[target.id].position) : null;

  const labelled = trade.parts.find((p) => p.id === (step ? partToUse(step) : picked));
  const labelText = labelled && (step ? `${gesture(step)}: ${labelled.label.toLowerCase()}` : labelled.label);

  const view = useMemo(() => {
    if (apart) {
      const part = trade.parts.find((p) => p.id === picked);
      return part ? closeUp(part) : trade.apartView!;
    }
    // The latest view asked for by a step so far, or the starting view.
    return trade.interactions.slice(0, done + 1).findLast((s) => s.view)?.view ?? trade.view;
  }, [trade, done, apart, picked]);

  const parts = (
    <>
      {trade.parts.map(
        (part) =>
          // Pulled apart, every piece on the list is there, whatever the job has done so far.
          (states[part.id].visible || (apart && !part.passive)) && (
            <Part
              key={part.id}
              part={part}
              position={apart ? add(part.position, part.apart ?? NONE) : states[part.id].position}
              turns={apart ? (part.startTurn ?? NONE) : states[part.id].turns}
              // Hidden rather than removed, so water carries on where it was afterwards.
              shown={!apart || !part.passive}
              step={step}
              slot={slot}
              slotTurn={slotTurn}
              // Pulled apart, it only stays with its leader if it has no place of its own.
              leader={apart && part.apart ? undefined : trade.parts.find((p) => p.id === part.fixedTo)}
              reducedMotion={reducedMotion}
              picked={apart && picked === part.id}
              onPick={apart ? onPick : undefined}
              onHoldChange={setHolding}
              dispatch={dispatch}
            />
          ),
      )}
      {source && slot && (
        <group position={slot} rotation={source.rotation}>
          <group rotation={slotTurn.map((t) => t * Math.PI * 2) as Vec3}>
            <PartShape part={source} ghost />
          </group>
        </group>
      )}
      {labelled && <LabelTracker label={label} part={labelled} />}
    </>
  );

  return (
    <>
      <Canvas
        shadows="percentage"
        dpr={[1, 2]}
        gl={{ toneMapping: trade.model ? ACESFilmicToneMapping : NoToneMapping }}
        camera={{ position: trade.view.from, fov: 38, near: 0.02, far: 60 }}
      >
        <CameraRig view={view} animate={!reducedMotion} />
        {trade.model ? (
          <Suspense>
            <RealLights place={trade.place ?? "kitchen"} />
            <ModelProvider url={trade.model} onReady={onReady}>
              {trade.place === "kitchen" && <Kitchen model={trade.model} />}
              {trade.place === "workshop" && <Workshop />}
              {parts}
            </ModelProvider>
          </Suspense>
        ) : (
          <>
            <PlainLights />
            {parts}
          </>
        )}
      </Canvas>
      {labelText && <PartLabel ref={label} text={labelText} holding={holding} />}
    </>
  );
}

const LIGHT = {
  kitchen: { hdr: "/hdr/interior.exr", sky: 0.75, sun: [2.4, 5, 5] as Vec3, strength: 2.2, reach: 2.8 },
  workshop: { hdr: "/hdr/interior.exr", sky: 0.75, sun: [2.4, 5, 5] as Vec3, strength: 2.2, reach: 2.8 },
  yard: { hdr: "/hdr/forest.exr", sky: 1.1, sun: [3.2, 7.5, 5] as Vec3, strength: 3, reach: 5 },
};

/** A real place, photographed in HDR, lights the model and shows up in the metal. */
function RealLights({ place }: { place: keyof typeof LIGHT }) {
  const { hdr, sky, sun, strength, reach } = LIGHT[place];
  const gl = useThree((s) => s.gl);

  // Shadows are only redrawn when a part moves. Part asks for that.
  useEffect(() => {
    gl.shadowMap.autoUpdate = false;
    gl.shadowMap.needsUpdate = true;
    return () => {
      gl.shadowMap.autoUpdate = true;
    };
  }, [gl]);

  return (
    <>
      <Environment files={hdr} environmentIntensity={sky} background={place === "yard"} backgroundBlurriness={0.06} />
      <directionalLight
        color="#fff1df"
        position={sun}
        intensity={strength}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-radius={5}
        shadow-bias={-0.0004}
        shadow-normalBias={0.01}
      >
        <orthographicCamera attach="shadow-camera" args={[-reach, reach, reach, -reach, 0.5, 18]} />
      </directionalLight>
    </>
  );
}

function PlainLights() {
  return (
    <>
      <hemisphereLight args={["#ffffff", "#b8c4d3", 1.9]} />
      <directionalLight
        position={[3, 6, 4]}
        intensity={1.7}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-normalBias={0.03}
      >
        <orthographicCamera attach="shadow-camera" args={[-4, 4, 4, -4, 0.1, 20]} />
      </directionalLight>
      <directionalLight position={[-3, 3, -5]} intensity={0.6} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <circleGeometry args={[3.4, 72]} />
        <meshStandardMaterial color={GROUND} roughness={1} />
      </mesh>
    </>
  );
}

function CameraRig({ view, animate }: { view: View; animate: boolean }) {
  const controls = useRef<CameraControls>(null);
  const placed = useRef(false);
  // Step back on narrow screens so the whole job fits. Rounded so small resizes don't move the camera.
  const back = useThree((s) => Math.round(Math.max(1, 1.2 / (s.size.width / s.size.height)) * 5) / 5);

  useEffect(() => {
    const [x, y, z] = view.from.map((v, i) => view.at[i] + (v - view.at[i]) * back);
    controls.current?.setLookAt(x, y, z, ...view.at, animate && placed.current);
    placed.current = true;
  }, [view, back, animate]);

  return (
    <CameraControls
      ref={controls}
      makeDefault
      smoothTime={0.35}
      minDistance={0.3}
      maxDistance={14}
      maxPolarAngle={Math.PI / 2 + 0.25}
      mouseButtons={{ left: ACTION.ROTATE, middle: ACTION.DOLLY, right: ACTION.TRUCK, wheel: ACTION.DOLLY }}
      touches={{ one: ACTION.TOUCH_ROTATE, two: ACTION.TOUCH_DOLLY_TRUCK, three: ACTION.NONE }}
    />
  );
}
