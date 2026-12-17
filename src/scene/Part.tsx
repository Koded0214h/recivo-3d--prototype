import type { CameraControls } from "@react-three/drei";
import { useFrame, useThree, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import { Euler, Plane, Quaternion, Raycaster, Vector2, Vector3, type Group } from "three";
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
/** How far a lifted part is dragged before it's all the way up. */
const LIFT_DISTANCE = 0.35;
const TURN = Math.PI * 2;

type Props = {
  part: PartData;
  position: Vec3;
  turns: Vec3;
  step: Interaction | undefined;
  /** Where the current drag step ends, or starts if the part is being pulled out. */
  slot: Vec3 | null;
  /** How the part is turned once it's in its slot. */
  slotTurn: Vec3;
  /** The part this one is fixed to, while it is. */
  leader?: PartData;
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
  slotTurn,
  leader,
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
  /** Where the drag is before any lift, for measuring how close it is to the slot. */
  const dragAt = useRef<Vector3 | null>(null);
  const endGesture = useRef<(() => void) | null>(null);
  /** Seconds since the part appeared. */
  const age = useRef(0);
  // Only places the part on mount; useFrame moves it from there.
  const [start] = useState(position);
  const [angles] = useState(() => new Euler(turns[0] * TURN, turns[1] * TURN, turns[2] * TURN));
  const follow = useFollow(part, leader);

  const camera = useThree((s) => s.camera);
  const canvas = useThree((s) => s.gl.domElement);
  const controls = useThree((s) => s.controls) as CameraControls | null;

  const active = step !== undefined && partToUse(step) === part.id;
  const led = leader !== undefined && step !== undefined && partToUse(step) === leader.id;
  const rest = useMemo(() => new Vector3(...position), [position]);

  useEffect(
    () => () => {
      endGesture.current?.();
      canvas.style.cursor = "";
    },
    [canvas],
  );

  useFrame(({ gl }, dt) => {
    if (!group.current || !spin.current) return;
    let moving = dragTo.current !== null || age.current === 0;
    age.current += dt;
    const speed = dragTo.current ? 30 : 8;
    const amount = reducedMotion ? 1 : 1 - Math.exp(-speed * dt);

    // Slower than moving, so you can see a nut or a handle going round.
    const turning = reducedMotion ? 1 : 1 - Math.exp(-3.5 * dt);
    // A new part turns to fit as it's carried over.
    const to = dragTo.current && step?.source ? slotTurn : turns;
    const left = [angles.x, angles.y, angles.z].map((angle, i) => to[i] * TURN - angle);
    if (left.some((angle) => Math.abs(angle) > 1e-4)) {
      moving = true;
      angles.x += left[0] * turning;
      angles.y += left[1] * turning;
      angles.z += left[2] * turning;
    }

    const followed = follow(group.current, spin.current, angles, amount);
    if (followed) {
      if (followed === "moved") moving = true;
    } else {
      const at = group.current.position;
      const goal = dragTo.current ?? rest;
      if (!at.equals(goal)) {
        moving = true;
        at.lerp(goal, amount);
        // Close enough: stop there, so a still scene is really still.
        if (at.distanceToSquared(goal) < 1e-8) at.copy(goal);
      }
      // Running water does its own turning.
      if (!part.water) spin.current.rotation.copy(angles);
    }
    if (part.water) {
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
      const at = fromPointer(px, py)?.add(offset);
      if (!at) return;
      dragAt.current = at.clone();
      const toCamera = camera.position.clone().sub(at);
      const lift = (step?.lift ?? 0) * Math.min(1, at.distanceTo(slotAt) / LIFT_DISTANCE);
      dragTo.current = at.add(toCamera.setLength(lift));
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
      const droppedAt = dragAt.current;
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
      dragAt.current = null;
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
  // That's also how a tap on the glass of a screen reaches the screen.
  const handlers = part.passive || (leader && !active)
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
        <PartShape part={part} active={active || led || picked} />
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

/**
 * Keeps a part in place on the one it's fixed to, however that one is moved or turned.
 * Returns a function for useFrame: false if the part isn't fixed to anything, else whether it moved.
 */
function useFollow(part: PartData, leader: PartData | undefined) {
  const scene = useThree((s) => s.scene);
  const [memo] = useState(() => ({
    following: leader !== undefined,
    /** From 1 to 0 while the part flies back to its leader from the pulled-apart view. */
    away: 0,
    at: new Vector3(),
    turn: new Quaternion(),
    from: new Vector3(),
    fromTurn: new Quaternion(),
  }));

  return (group: Group, spin: Group, angles: Euler, amount: number): false | "moved" | "still" => {
    const lead = leader && scene.getObjectByName(leader.id);
    if (!lead) {
      // Carry on from however the leader had turned it.
      if (memo.following) angles.setFromQuaternion(spin.quaternion);
      memo.following = false;
      return false;
    }
    const { at, turn, from, fromTurn } = memo;
    const leadTurn = lead.children[0].quaternion;
    at.set(...part.position)
      .sub(from.set(...leader.position))
      .applyQuaternion(leadTurn)
      .add(lead.position);
    turn.setFromEuler(angles).premultiply(leadTurn);

    if (!memo.following) memo.away = 1;
    memo.following = true;
    memo.away *= 1 - amount;
    if (memo.away < 0.001) memo.away = 0;
    if (memo.away) {
      at.lerp(group.position, 1 - amount);
      turn.slerp(fromTurn.copy(spin.quaternion), 1 - amount);
    }
    const still = group.position.equals(at) && spin.quaternion.equals(turn);
    group.position.copy(at);
    spin.quaternion.copy(turn);
    return still ? "still" : "moved";
  };
}
