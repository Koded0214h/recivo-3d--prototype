import { Outlines } from "@react-three/drei";
import { useMemo } from "react";
import { CatmullRomCurve3, Vector3 } from "three";
import type { Part, Shape, Vec3 } from "../trades/types";
import { ACCENT, FAULT } from "./colors";
import { ModelPiece } from "./Model";

const OUTLINE_PX = 3;

/** Draws one part: the real piece if its trade has a model, a plain shape if not. */
export function PartShape({ part, active, ghost }: { part: Part; active?: boolean; ghost?: boolean }) {
  if (part.shape.kind === "model") return <ModelPiece part={part} active={active} ghost={ghost} />;

  const opacity = ghost ? 0.3 : (part.opacity ?? 1);
  const material = (
    <>
      <meshStandardMaterial
        color={ghost ? ACCENT : part.faulty ? FAULT : part.color}
        roughness={0.55}
        metalness={0.1}
        transparent={opacity < 1}
        opacity={opacity}
        depthWrite={opacity === 1}
      />
      {active && <Outlines color={ACCENT} thickness={OUTLINE_PX * window.devicePixelRatio} />}
    </>
  );
  const castShadow = !ghost && !part.passive;
  return <ShapeMesh shape={part.shape} castShadow={castShadow} material={material} />;
}

type MeshProps = { castShadow: boolean; material: React.ReactNode };

function ShapeMesh({ shape, castShadow, material }: MeshProps & { shape: Exclude<Shape, { kind: "model" }> }) {
  const shadow = { castShadow, receiveShadow: castShadow };
  switch (shape.kind) {
    case "box":
      return (
        <mesh {...shadow}>
          <boxGeometry args={shape.size} />
          {material}
        </mesh>
      );
    case "cylinder":
      return (
        <mesh {...shadow}>
          <cylinderGeometry args={[shape.radius, shape.radius, shape.length, 32]} />
          {material}
        </mesh>
      );
    case "tube":
      return <Tube points={shape.points} radius={shape.radius} castShadow={castShadow} material={material} />;
    case "rods":
      return shape.points.map((point, i) => (
        <mesh key={i} position={point} {...shadow}>
          <cylinderGeometry args={[shape.radius, shape.radius, shape.length, 12]} />
          {material}
        </mesh>
      ));
    case "tray": {
      const [w, h, d] = shape.size;
      const t = 0.04;
      const walls: { at: Vec3; size: Vec3 }[] = [
        { at: [0, -h / 2 + t / 2, 0], size: [w, t, d] },
        { at: [-w / 2 + t / 2, 0, 0], size: [t, h, d] },
        { at: [w / 2 - t / 2, 0, 0], size: [t, h, d] },
        { at: [0, 0, -d / 2 + t / 2], size: [w, h, t] },
        { at: [0, 0, d / 2 - t / 2], size: [w, h, t] },
      ];
      return walls.map(({ at, size }, i) => (
        <mesh key={i} position={at} {...shadow}>
          <boxGeometry args={size} />
          {material}
        </mesh>
      ));
    }
  }
}

function Tube({ points, radius, castShadow, material }: MeshProps & { points: Vec3[]; radius: number }) {
  const curve = useMemo(() => new CatmullRomCurve3(points.map((p) => new Vector3(...p))), [points]);
  return (
    <mesh castShadow={castShadow} receiveShadow={castShadow}>
      <tubeGeometry args={[curve, 48, radius, 20]} />
      {material}
    </mesh>
  );
}
