import { CameraControls, CameraControlsImpl } from "@react-three/drei";
import { Canvas, useThree } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import { partStates, partToUse, type FixAction } from "../fix/fixReducer";
import type { Trade, Vec3 } from "../trades/types";
import { GROUND } from "./colors";
import { Part } from "./Part";
import { LabelTracker, PartLabel } from "./PartLabel";
import { PartShape } from "./PartShape";

const { ACTION } = CameraControlsImpl;

type Props = { trade: Trade; done: number; dispatch: (action: FixAction) => void };

export function Stage({ trade, done, dispatch }: Props) {
  const [reducedMotion] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [holding, setHolding] = useState(false);
  const label = useRef<HTMLDivElement>(null);
  const states = useMemo(() => partStates(trade, done), [trade, done]);

  const step = trade.interactions[done];
  const activePart = step && trade.parts.find((p) => p.id === partToUse(step));
  const source = step?.source && trade.parts.find((p) => p.id === step.source);
  const slot = step?.source ? trade.parts.find((p) => p.id === step.target)!.position : null;

  // The latest view asked for by a step so far, or the starting view.
  const view = trade.interactions.slice(0, done + 1).findLast((s) => s.view)?.view ?? trade.camera;

  return (
    <>
      <Canvas flat shadows="percentage" dpr={[1, 2]} camera={{ position: trade.camera, fov: 38 }}>
        <CameraRig view={view} lookAt={trade.lookAt} animate={!reducedMotion} />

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

        {trade.parts.map(
          (part) =>
            states[part.id].visible && (
              <Part
                key={part.id}
                part={part}
                position={states[part.id].position}
                step={step}
                slot={slot}
                reducedMotion={reducedMotion}
                onHoldChange={setHolding}
                dispatch={dispatch}
              />
            ),
        )}

        {source && slot && (
          <group position={slot} rotation={source.rotation}>
            <PartShape part={source} ghost />
          </group>
        )}
        {activePart && <LabelTracker label={label} part={activePart} />}
      </Canvas>
      {activePart && <PartLabel ref={label} part={activePart} step={step} holding={holding} />}
    </>
  );
}

function CameraRig({ view, lookAt, animate }: { view: Vec3; lookAt: Vec3; animate: boolean }) {
  const controls = useRef<CameraControls>(null);
  const placed = useRef(false);
  // Step back on narrow screens so the whole job fits. Rounded so small resizes don't move the camera.
  const back = useThree((s) => Math.round(Math.max(1, 1.2 / (s.size.width / s.size.height)) * 5) / 5);

  useEffect(() => {
    const [x, y, z] = view.map((v, i) => lookAt[i] + (v - lookAt[i]) * back);
    controls.current?.setLookAt(x, y, z, ...lookAt, animate && placed.current);
    placed.current = true;
  }, [view, lookAt, back, animate]);

  return (
    <CameraControls
      ref={controls}
      makeDefault
      minDistance={2}
      maxDistance={14}
      maxPolarAngle={Math.PI / 2 - 0.03}
      mouseButtons={{ left: ACTION.ROTATE, middle: ACTION.DOLLY, right: ACTION.NONE, wheel: ACTION.DOLLY }}
      touches={{ one: ACTION.TOUCH_ROTATE, two: ACTION.TOUCH_DOLLY, three: ACTION.NONE }}
    />
  );
}
