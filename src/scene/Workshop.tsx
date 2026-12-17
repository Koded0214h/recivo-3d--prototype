import { useMemo } from "react";
import {
  type BufferGeometry,
  CanvasTexture,
  CylinderGeometry,
  FrontSide,
  LatheGeometry,
  type Material,
  MeshStandardMaterial,
  PlaneGeometry,
  RepeatWrapping,
  SRGBColorSpace,
  TorusGeometry,
  Vector2,
} from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

/**
 * The wall behind the repair bench. Scenery only: it has no handlers, so clicks pass through.
 *
 * Millimetres: x right, y up from the bench, z towards you. The bench itself is in the model.
 */
const WALL = -352;
const BOARD = { x: [-520, 420], y: [120, 640], front: WALL + 16 };
const HOLE = 25;

/** One pegboard hole, repeated. */
function pegboard() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 128;
  const c = canvas.getContext("2d")!;
  c.fillStyle = "#dfe3e6";
  c.fillRect(0, 0, 128, 128);
  const hole = c.createRadialGradient(64, 60, 4, 64, 64, 17);
  hole.addColorStop(0, "#2a2f35");
  hole.addColorStop(0.8, "#454c54");
  hole.addColorStop(1, "#c3c9ce");
  c.fillStyle = hole;
  c.beginPath();
  c.arc(64, 64, 17, 0, Math.PI * 2);
  c.fill();
  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  map.wrapS = map.wrapT = RepeatWrapping;
  map.anisotropy = 8;
  return map;
}

const plain = (color: string, roughness = 0.6, metalness = 0) =>
  new MeshStandardMaterial({ color, roughness, metalness });

function buildWorkshop() {
  const shapes: Record<string, BufferGeometry[]> = {};
  const add = (material: string, g: BufferGeometry) =>
    (shapes[material] ??= []).push(g.index ? g.toNonIndexed() : g);
  const box = (material: string, w: number, h: number, d: number, x: number, y: number, z: number, soft = 2) =>
    add(material, new RoundedBoxGeometry(w, h, d, 3, soft).translate(x, y, z));
  /** Turned shape hanging down from (x, y). Profile is [radius, distance down]. */
  const hang = (material: string, profile: [number, number][], x: number, y: number, z: number) => {
    const points = profile.map(([r, down]) => new Vector2(r, -down)).reverse();
    add(material, new LatheGeometry(points, 28).translate(x, y, z));
  };

  add("wall", new PlaneGeometry(6000, 2600).translate(0, 1000, WALL));

  const [x0, x1] = BOARD.x;
  const [y0, y1] = BOARD.y;
  const board = new PlaneGeometry(x1 - x0, y1 - y0).translate((x0 + x1) / 2, (y0 + y1) / 2, BOARD.front);
  const { position, uv } = board.attributes;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, position.getX(i) / HOLE, position.getY(i) / HOLE);
  add("pegboard", board);
  for (const y of [y0, y1]) box("frame", x1 - x0 + 24, 14, 22, (x0 + x1) / 2, y, WALL + 11);
  for (const x of [x0, x1]) box("frame", 14, y1 - y0 + 14, 22, x, (y0 + y1) / 2, WALL + 11);

  // Screwdrivers in a rack, biggest first.
  const z = BOARD.front + 18;
  box("frame", 260, 10, 34, -345, 560, z - 2);
  ["red", "blue", "yellow", "red", "blue", "yellow", "red"].forEach((color, i) => {
    const s = 1.15 - i * 0.07;
    const x = -450 + i * 35;
    hang(color, [[0, 0], [6 * s, 1], [8 * s, 6], [8.5 * s, 40 * s], [7 * s, 62 * s], [9 * s, 78 * s], [5 * s, 88 * s], [0, 88 * s]], x, 608, z);
    hang("steel", [[0, 0], [2.6 * s, 0], [2.6 * s, 95 * s], [1.6 * s, 104 * s], [0, 104 * s]], x, 608 - 88 * s, z);
  });

  // Tweezers, side by side.
  [-150, -118, -86].forEach((x, i) => {
    for (const side of [-1, 1]) {
      const arm = new RoundedBoxGeometry(5, 120, 2.5, 2, 1).rotateZ(side * 0.035).translate(x + side * 3.4, 540, z - 8);
      add(i === 1 ? "black" : "steel", arm);
    }
    box(i === 1 ? "black" : "steel", 11, 16, 4, x, 600, z - 8, 1.5);
  });

  // Rolls of tape on a peg.
  [["kapton", 60, 26], ["blue", 130, 30], ["black", 196, 24]].forEach(([color, x, r]) => {
    add(color as string, new TorusGeometry(r as number, 8, 12, 48).scale(1, 1, 1.4).translate(x as number, 560, z));
    add("steel", new CylinderGeometry(3, 3, 40, 16).rotateX(Math.PI / 2).translate(x as number, 560 + (r as number) - 11, z));
  });

  // Small drawers for screws and spares.
  for (let row = 0; row < 3; row++) {
    for (let col = 0; col < 6; col++) {
      const [x, y] = [-470 + col * 72, 160 + row * 58];
      box("shell", 70, 56, 70, x, y, BOARD.front + 36);
      box(["drawer", "blue", "drawer", "yellow"][(row * 2 + col) % 4], 60, 44, 6, x, y, BOARD.front + 73);
      box("shell", 22, 6, 10, x, y + 8, BOARD.front + 79);
    }
  }

  // Bench power supply, with its two dials and sockets.
  const supply = { x: 320, z: WALL + 110 };
  box("shell", 190, 130, 150, supply.x, 68, supply.z, 6);
  box("black", 168, 46, 4, supply.x, 100, supply.z + 75);
  for (const [x, material] of [[-45, "red"], [-10, "black"]] as const) {
    add(material, new CylinderGeometry(7, 8, 16, 24).rotateX(Math.PI / 2).translate(supply.x + x, 40, supply.z + 82));
  }
  for (const x of [35, 68]) {
    add("black", new CylinderGeometry(11, 12, 14, 32).rotateX(Math.PI / 2).translate(supply.x + x, 42, supply.z + 81));
  }

  return Object.entries(shapes).map(([material, parts]) => ({ material, geometry: mergeGeometries(parts) }));
}

export function Workshop() {
  const pieces = useMemo(() => {
    const materials: Record<string, Material> = {
      wall: new MeshStandardMaterial({ color: "#b9c6cf", roughness: 0.95, side: FrontSide }),
      pegboard: new MeshStandardMaterial({ map: pegboard(), roughness: 0.7, side: FrontSide }),
      frame: plain("#8b959e", 0.5, 0.3),
      steel: plain("#c9ced2", 0.28, 1),
      shell: plain("#39434e", 0.55),
      drawer: plain("#d8dee3", 0.3),
      black: plain("#15181c", 0.4),
      red: plain("#b3342f", 0.45),
      blue: plain("#2f5fa8", 0.45),
      yellow: plain("#d9a032", 0.45),
      kapton: plain("#b5722a", 0.3),
    };
    return buildWorkshop().map(({ material, geometry }) => ({ name: material, geometry, material: materials[material] }));
  }, []);

  return (
    <group scale={0.013}>
      {pieces.map(({ name, geometry, material }) => (
        <mesh key={name} geometry={geometry} material={material} castShadow={name !== "wall"} receiveShadow />
      ))}
    </group>
  );
}
