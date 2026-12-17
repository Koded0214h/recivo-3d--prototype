import { Outlines, useGLTF } from "@react-three/drei";
import { useThree } from "@react-three/fiber";
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { type BufferGeometry, Euler, type Material, Matrix4, Mesh, type Object3D } from "three";
import type { Part } from "../trades/types";
import { ACCENT } from "./colors";
import { finish } from "./finish";

const Nodes = createContext<Record<string, Object3D>>({});

/** Loads a trade's model file and makes its pieces available to the parts inside. */
export function ModelProvider({ url, onReady, children }: { url: string; onReady: () => void; children: ReactNode }) {
  const { nodes } = useGLTF(url);
  const { gl, scene, camera } = useThree();
  const [ready, setReady] = useState(false);

  // Shaders take seconds to compile the first time. Do it in the background and
  // keep the model hidden until then, so the page doesn't freeze.
  useEffect(() => {
    let cancelled = false;
    void gl.compileAsync(scene, camera).then(() => {
      if (cancelled) return;
      setReady(true);
      gl.shadowMap.needsUpdate = true;
      onReady();
    });
    return () => {
      cancelled = true;
    };
  }, [gl, scene, camera, onReady]);

  return (
    <Nodes value={nodes}>
      <group visible={ready}>{children}</group>
    </Nodes>
  );
}

type Surface = { geometry: BufferGeometry; material: Material | Material[]; matrix: Matrix4 };

/** Draws the model's object named after the part. A part with several materials is several meshes. */
export function ModelPiece({ part, active, ghost }: { part: Part; active?: boolean; ghost?: boolean }) {
  const node = useContext(Nodes)[part.id];

  const surfaces = useMemo(() => {
    if (!node) throw new Error(`The model has no object named "${part.id}"`);
    const out: Surface[] = [];
    node.updateWorldMatrix(true, true);
    // The app places and tilts parts itself, so take the model's own placement back out.
    const unplace = new Matrix4()
      .makeRotationFromEuler(new Euler(...(part.rotation ?? [0, 0, 0])))
      .setPosition(...part.position)
      .invert();
    node.traverse((child) => {
      if (!(child instanceof Mesh)) return;
      out.push({
        geometry: child.geometry,
        material: finish(child.material),
        matrix: unplace.clone().multiply(child.matrixWorld),
      });
    });
    return out;
  }, [node, part]);

  return surfaces.map(({ geometry, material, matrix }, i) => (
    <mesh
      key={i}
      geometry={geometry}
      material={ghost ? undefined : material}
      matrix={matrix}
      matrixAutoUpdate={false}
      castShadow={!ghost && !part.passive && !(material as Material).transparent}
      receiveShadow={!ghost}
    >
      {ghost && <meshStandardMaterial color={ACCENT} transparent opacity={0.35} depthWrite={false} />}
      {/* Clear glass would show the outline's inside. */}
      {active && !(material as Material).transparent && <Outlines color={ACCENT} thickness={2.5 * window.devicePixelRatio} angle={0} toneMapped={false} />}
    </mesh>
  ));
}
