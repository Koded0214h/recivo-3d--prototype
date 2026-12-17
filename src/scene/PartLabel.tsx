import { useFrame } from "@react-three/fiber";
import { useMemo, type RefObject } from "react";
import { Vector3 } from "three";
import type { Part } from "../trades/types";
import { HOLD_MS } from "./Part";

type LabelProps = { ref: RefObject<HTMLDivElement | null>; text: string; holding: boolean };

/** Page element that floats over a part. LabelTracker keeps it in place. */
export function PartLabel({ ref, text, holding }: LabelProps) {
  return (
    <div
      ref={ref}
      aria-hidden
      className="pointer-events-none absolute top-0 left-0 overflow-hidden rounded-md bg-accent px-2.5 py-1 text-sm font-semibold whitespace-nowrap text-white select-none"
    >
      {holding && (
        <span
          className="absolute inset-0 origin-left bg-accent-dark"
          style={{ animation: `hold-fill ${HOLD_MS}ms linear` }}
        />
      )}
      <span className="relative">{text}</span>
    </div>
  );
}

/** Lives inside the canvas and moves the label with the part. */
export function LabelTracker({ label, part }: { label: RefObject<HTMLDivElement | null>; part: Part }) {
  const at = useMemo(() => new Vector3(), []);
  useFrame(({ scene, camera, size }) => {
    const object = scene.getObjectByName(part.id);
    if (!object || !label.current) return;
    // A spare that starts out lying down keeps its label at its own top edge.
    const frame = part.startTurn ? object.children[0] : object;
    at.set(...(part.labelAt ?? [0, 0.3, 0]))
      .applyMatrix4(frame.matrixWorld)
      .project(camera);
    // Stays on the stage, even when the part is near its edge.
    const inside = (n: number, length: number, label: number) =>
      Math.max(label / 2 + 8, Math.min(length - label / 2 - 8, n));
    const x = inside(((at.x + 1) / 2) * size.width, size.width, label.current.offsetWidth);
    const y = inside(((1 - at.y) / 2) * size.height, size.height, label.current.offsetHeight);
    label.current.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
  });
  return null;
}
