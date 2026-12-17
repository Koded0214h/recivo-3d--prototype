import type { CameraControls } from "@react-three/drei";
import { useFrame, useThree, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import { Plane, Raycaster, Vector2, Vector3, type Group } from "three";
import { partToUse, type FixAction } from "../fix/fixReducer";
import type { Interaction, Part as PartData, Vec3 } from "../trades/types";
import { PartShape } from "./PartShape";
import { moveWater } from "./water";

export const HOLD_MS = 700;
/** Moving further than this, in pixels, means the user is orbiting and not pressing. */
const PRESS_SLOP = 8;
/** How close to its slot a dragged part must be dropped. */
const SNAP_DISTANCE = 0.45;
/** How far a part must be pulled before it counts as out. */
const PULL_DISTANCE = 0.4;

type Props = {
  part: PartData;
  position: Vec3;
  turns: Vec3;
  step: Interaction | undefined;
  /** Where the current drag step ends, or starts if the part is being pulled out. */
  slot: Vec3 | null;
  reducedMotion: boolean;
  shown?: boolean;
  /** Picked in the pulled-apart view. */
  picked: boolean;
  /** Replaces the fix gestures: a tap just picks the part. */
  onPick?: (id: string) => void;
  onHoldChange: (holding: boolean) => void;
  dispatch: (action: FixAction) => void;
};

export function Part({
  part,
  position,
  turns,
  step,
  slot,
  reducedMotion,
  shown = true,
  picked,
  onPick,
  onHoldChange,
  dispatch,
}: Props) {
  const spin = useRef<Group>(null);
  const group = useRef<Group>(null);
  const dragTo = useRef<Vector3 | null>(null);
  const endGesture = useRef<(() => void) | null>(null);
  // Only places the part on mount; useFrame moves it from there.
  /** Seconds since the part appeared. */
  const age = useRef(0);
  // Only places the part on mount; useFrame moves it from there.
  const [start] = useState(position);

  const camera = useThree((s) => s.camera);
  const canvas = useThree((s) => s.gl.domElement);
  const controls = useThree((s) => s.controls) as CameraControls | null;

  const active = step !== undefined && partToUse(step) === part.id;
  const rest = useMemo(() => new Vector3(...position), [position]);

  useEffect(
    () => () => {
      endGesture.current?.();
      canvas.style.cursor = "";
    },
    [canvas],
  );

  useFrame(({ gl }, dt) => {
    let moving = dragTo.current !== null || age.current === 0;
    age.current += dt;
    const speed = dragTo.current ? 30 : 8;
    const amount = reducedMotion ? 1 : 1 - Math.exp(-speed * dt);
    const at = group.current?.position;
    if (at && !at.equals(rest)) {
      moving = true;
      at.lerp(dragTo.current ?? rest, amount);
      // Close enough: stop there, so a still scene is really still.
      if (!dragTo.current && at.distanceToSquared(rest) < 1e-8) at.copy(rest);
    } else if (dragTo.current) at?.lerp(dragTo.current, amount);

    const rotation = spin.current?.rotation;
    if (rotation) {
      // Slower than moving, so you can see a nut or a handle going round.
      const step = reducedMotion ? 1 : 1 - Math.exp(-3.5 * dt);
      const left = [rotation.x, rotation.y, rotation.z].map((angle, i) => turns[i] * Math.PI * 2 - angle);
      if (part.water === undefined && left.some((angle) => Math.abs(angle) > 1e-4)) {
        moving = true;
        rotation.x += left[0] * step;
        rotation.y += left[1] * step;
        rotation.z += left[2] * step;
      }
    }
    if (part.water && spin.current) {
      moveWater(spin.current, part, reducedMotion ? Infinity : age.current);
    }
    if (moving && !part.passive) gl.shadowMap.needsUpdate = true;
  });

  /** Follows the pointer on a plane that faces the camera and runs through the slot. */
  function startDrag(slotAt: Vector3, x: number, y: number) {
    const plane = new Plane().setFromNormalAndCoplanarPoint(camera.getWorldDirection(new Vector3()), slotAt);
    const raycaster = new Raycaster();
    const onPlane = (ndc: Vector2) => {
      raycaster.setFromCamera(ndc, camera);
      return raycaster.ray.intersectPlane(plane, new Vector3());
    };
    const fromPointer = (px: number, py: number) => {
      const r = canvas.getBoundingClientRect();
      return onPlane(new Vector2(((px - r.left) / r.width) * 2 - 1, 1 - ((py - r.top) / r.height) * 2));
    };

    // Keep the spot the user grabbed under the pointer.
    const ndc = group.current!.position.clone().project(camera);
    const origin = onPlane(new Vector2(ndc.x, ndc.y));
    const grabbed = fromPointer(x, y);
    if (!origin || !grabbed) return null;
    const offset = origin.sub(grabbed);

    return (px: number, py: number) => {
      const at = fromPointer(px, py);
      if (at) dragTo.current = at.add(offset);
    };
  }

  function onPointerDown(e: ThreeEvent<PointerEvent>) {
    e.stopPropagation();
    const { button, isPrimary, pointerId, clientX: x0, clientY: y0 } = e.nativeEvent;
    if (button !== 0 || !isPrimary || endGesture.current) return;

    const slotAt = active && step.type === "drag" && slot ? new Vector3(...slot) : null;
    const drag = slotAt && startDrag(slotAt, x0, y0);
    if (drag) {
      if (controls) controls.enabled = false;
      canvas.style.cursor = "grabbing";
    }

    let moved = false;
    let holdTimer: number | undefined;
    if (active && step.type === "tap_hold") {
      onHoldChange(true);
      holdTimer = window.setTimeout(() => {
        end();
        dispatch({ type: "act", gesture: "tap_hold", part: part.id });
      }, HOLD_MS);
    }

    const onMove = (ev: PointerEvent) => {
      if (ev.pointerId !== pointerId) return;
      if (!moved && Math.hypot(ev.clientX - x0, ev.clientY - y0) > PRESS_SLOP) {
        moved = true;
        window.clearTimeout(holdTimer);
        onHoldChange(false);
      }
      if (moved) drag?.(ev.clientX, ev.clientY);
    };
    const onUp = (ev: PointerEvent) => {
      if (ev.pointerId !== pointerId) return;
      const droppedAt = dragTo.current;
      end();
      if (ev.type === "pointercancel") return;
      if (!moved) onPick ? onPick(part.id) : dispatch({ type: "act", gesture: "tap", part: part.id });
      else if (slotAt && droppedAt) {
        const distance = droppedAt.distanceTo(slotAt);
        const worked = step?.source ? distance < SNAP_DISTANCE : distance > PULL_DISTANCE;
        dispatch(worked ? { type: "act", gesture: "drag", part: part.id } : { type: "missed" });
      }
    };
    const end = () => {
      window.clearTimeout(holdTimer);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      dragTo.current = null;
      endGesture.current = null;
      canvas.style.cursor = "";
      if (drag && controls) controls.enabled = true;
      onHoldChange(false);
    };
    endGesture.current = end;
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  }

  // Parts without handlers are skipped by the raycaster, so clicks pass through them.
  const handlers = part.passive
    ? {}
    : {
        onPointerDown,
        onPointerOver: (e: ThreeEvent<PointerEvent>) => {
          e.stopPropagation();
          if (!dragTo.current) canvas.style.cursor = active && step.type === "drag" ? "grab" : "pointer";
        },
        onPointerOut: () => {
          if (!dragTo.current) canvas.style.cursor = "";
        },
      };

  return (
    <group ref={group} name={part.id} visible={shown} position={start} rotation={part.rotation} {...handlers}>
      <group ref={spin}>
        <PartShape part={part} active={active || picked} />
      </group>
      {active && part.hitSize && (
        <mesh>
          <boxGeometry args={part.hitSize} />
          <meshBasicMaterial transparent opacity={0} depthWrite={false} />
        </mesh>
      )}
    </group>
  );
}
