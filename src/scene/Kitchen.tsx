import { useGLTF } from "@react-three/drei";
import { useMemo } from "react";
import {
  type BufferGeometry,
  CylinderGeometry,
  FrontSide,
  LatheGeometry,
  type Material,
  MeshBasicMaterial,
  MeshStandardMaterial,
  PlaneGeometry,
  TorusGeometry,
  Vector2,
} from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

/**
 * The rest of the kitchen around the sink. Scenery only: it has no handlers, so clicks pass through.
 * It borrows the sink model's materials so the two match.
 *
 * Centimetres, like the Blender script: x right, y towards the sink wall, z up.
 */
const LEFT = -240;
const RIGHT = 240;
const BACK = 28;
const FRONT = -380;
const CEILING = 255;

type Range = [number, number];

/** How many cm one texture repeat covers. Same numbers as blender/plumbing.py. */
const TILE: Record<string, number> = { paint: 25, oak: 60, birch: 45, stone: 22, tile: 34, steel: 24, plaster: 40 };

/** Gives the same "random" kitchen every time. */
function seeded(seed: number) {
  return () => (seed = (seed * 16807) % 2147483647) / 2147483647;
}

/** Collects shapes by material, so the whole kitchen is only a handful of draws. */
class Builder {
  private parts: Record<string, BufferGeometry[]> = {};
  private random = seeded(11);

  add(material: string, geometry: BufferGeometry) {
    (this.parts[material] ??= []).push(geometry.index ? geometry.toNonIndexed() : geometry);
  }

  /** Box with soft edges. `upright` runs the wood grain up instead of across. */
  box(material: string, x: Range, y: Range, z: Range, { soft = 0.2, upright = false, along = false } = {}) {
    const size = [x, y, z].map(([a, b]) => b - a);
    const g = new RoundedBoxGeometry(size[0], size[1], size[2], 2, Math.min(soft, Math.min(...size) * 0.45));
    g.translate((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2);

    const tile = TILE[material] ?? 20;
    const [du, dv] = [this.random(), this.random()];
    const { position, normal, uv } = g.attributes;
    for (let i = 0; i < position.count; i++) {
      const p = [position.getX(i), position.getY(i), position.getZ(i)];
      const n = [normal.getX(i), normal.getY(i), normal.getZ(i)].map(Math.abs);
      const facing = n.indexOf(Math.max(...n));
      let [u, v] = facing === 0 ? [p[1], p[2]] : facing === 1 ? [p[0], p[2]] : [p[0], p[1]];
      if (upright || along) [u, v] = [v, u];
      uv.setXY(i, u / tile + du, v / tile + dv);
    }
    this.add(material, g);
  }

  /** Round thing standing at (x, y, z). */
  cylinder(material: string, r: number, height: number, x: number, y: number, z: number, axis: "x" | "y" | "z" = "z") {
    const g = new CylinderGeometry(r, r, height, 28);
    if (axis === "z") g.rotateX(Math.PI / 2);
    if (axis === "x") g.rotateZ(Math.PI / 2);
    g.translate(x, y, z);
    this.add(material, g);
  }

  ring(material: string, r: number, tube: number, x: number, y: number, z: number) {
    this.add(material, new TorusGeometry(r, tube, 8, 36).translate(x, y, z));
  }

  /** Spun shape from (radius, height) points. */
  spin(material: string, profile: [number, number][], x: number, y: number, z: number) {
    const g = new LatheGeometry(
      profile.map(([r, h]) => new Vector2(r, h)),
      40,
    );
    this.add(material, g.rotateX(Math.PI / 2).translate(x, y, z));
  }

  /** Wall-like sheet you can only see from one side, so the camera can sit behind it. */
  sheet(material: string, width: number, height: number, place: (g: PlaneGeometry) => BufferGeometry) {
    const g = new PlaneGeometry(width, height);
    const tile = TILE.plaster;
    for (let i = 0; i < 4; i++) {
      g.attributes.uv.setXY(i, (g.attributes.uv.getX(i) * width) / tile, (g.attributes.uv.getY(i) * height) / tile);
    }
    this.add(material, place(g));
  }

  build() {
    return Object.entries(this.parts).map(([material, list]) => ({ material, geometry: mergeGeometries(list) }));
  }
}

/** Framed door or drawer front with a bar handle. Faces the room. */
function front(b: Builder, x: Range, z: Range, y: number, handle: "left" | "right" | "top") {
  const [x0, x1] = [x[0] + 0.2, x[1] - 0.2];
  const [z0, z1] = [z[0] + 0.2, z[1] - 0.2];
  const rail = Math.min(6, (z1 - z0) / 4);
  b.box("paint", [x0 + 1, x1 - 1], [y - 1.2, y], [z0 + 1, z1 - 1], { soft: 0 });
  b.box("paint", [x0, x0 + rail], [y - 2, y], [z0, z1], { upright: true });
  b.box("paint", [x1 - rail, x1], [y - 2, y], [z0, z1], { upright: true });
  b.box("paint", [x0 + rail, x1 - rail], [y - 2, y], [z0, z0 + rail]);
  b.box("paint", [x0 + rail, x1 - rail], [y - 2, y], [z1 - rail, z1]);

  const out = y - 4.6;
  if (handle === "top") {
    const [mx, hz] = [(x0 + x1) / 2, z1 - rail / 2];
    b.cylinder("steel", 0.5, 14, mx, out, hz, "x");
    for (const s of [-5, 5]) b.cylinder("steel", 0.4, 3, mx + s, y - 3.2, hz, "y");
  } else {
    const hx = handle === "left" ? x0 + rail / 2 : x1 - rail / 2;
    const hz = z0 > 100 ? z0 + 13 : z1 - 13;
    b.cylinder("steel", 0.5, 14, hx, out, hz);
    for (const s of [-5, 5]) b.cylinder("steel", 0.4, 3, hx, y - 3.2, hz + s, "y");
  }
}

function buildKitchen() {
  const b = new Builder();
  const random = seeded(5);

  // Floorboards carry on from the model's own patch of floor.
  for (let x = -98 - 15.1 * 10; x < RIGHT; x += 15.1) {
    let y = FRONT - random() * 80;
    while (y < BACK) {
      const end = Math.min(BACK, y + 90 + random() * 70);
      // Leave out what the model already covers.
      const inModel = x > -99 && x < 98;
      const stop = inModel ? Math.min(end, -82.2) : end;
      if (stop - y > 1) b.box("oak", [x, x + 15], [y, stop - 0.2], [-2, 0], { along: true, soft: 0.12 });
      y = end;
    }
  }

  // Walls and ceiling.
  const wide = RIGHT - LEFT;
  const deep = BACK - FRONT;
  const midY = (BACK + FRONT) / 2;
  b.sheet("wall", wide, CEILING, (g) => g.rotateX(Math.PI / 2).translate(0, BACK + 0.2, CEILING / 2));
  b.sheet("wall", deep, CEILING, (g) =>
    g
      .rotateX(Math.PI / 2)
      .rotateZ(Math.PI / 2)
      .translate(LEFT, midY, CEILING / 2),
  );
  b.sheet("wall", deep, CEILING, (g) =>
    g
      .rotateX(Math.PI / 2)
      .rotateZ(-Math.PI / 2)
      .translate(RIGHT, midY, CEILING / 2),
  );
  b.sheet("wall", wide, CEILING, (g) =>
    g
      .rotateX(Math.PI / 2)
      .rotateZ(Math.PI)
      .translate(0, FRONT, CEILING / 2),
  );
  b.sheet("wall", wide, deep, (g) => g.rotateX(Math.PI).translate(0, midY, CEILING));
  b.box("white", [LEFT, LEFT + 1.4], [FRONT, -32], [0, 9]);
  b.box("white", [RIGHT - 1.4, RIGHT], [FRONT, -45], [0, 9]);
  b.box("white", [LEFT, 40], [FRONT, FRONT + 1.4], [0, 9]);
  b.box("white", [138, RIGHT], [FRONT, FRONT + 1.4], [0, 9]);

  // Tiles either side of the model's tiled wall.
  for (const [from, to] of [
    [LEFT, -75],
    [75, 165],
  ]) {
    b.box("grout", [from, to], [27.4, 28.1], [89, 134.8], { soft: 0 });
    for (let x = from; x < to; x += 15) {
      for (let row = 0; row < 6; row++) {
        const z = 89.2 + row * 7.6;
        b.box("tile", [x + 0.12, x + 14.88], [27 + random() * 0.12, 28], [z + 0.12, z + 7.48], { soft: 0.25 });
      }
    }
  }

  // Lower units: three on the left, drawers on the right.
  const unit = ([x0, x1]: Range) => {
    b.box("paint", [x0, x1], [-25.9, 27], [10, 86], { soft: 0.1 });
    b.box("paint", [x0, x1], [-20.5, -19], [0, 10], { soft: 0 });
  };
  for (const x of [LEFT, -175, -110]) {
    unit([x, x + 65]);
    front(b, [x, x + 32.5], [10, 86], -26, "right");
    front(b, [x + 32.5, x + 65], [10, 86], -26, "left");
  }
  unit([45, 105]);
  for (const [z0, z1] of [
    [10, 37],
    [37, 64],
    [64, 86],
  ]) {
    front(b, [45, 105], [z0, z1], -26, "top");
  }
  b.box("stone", [LEFT, -65.1], [-32, BACK], [86, 89], { soft: 0.3 });
  b.box("stone", [65.1, 105], [-32, BACK], [86, 89], { soft: 0.3 });

  // Upper cupboards.
  for (const x of [LEFT, -185, -130]) {
    b.box("paint", [x, x + 55], [-5, BACK], [146, 222], { soft: 0.1 });
    front(b, [x, x + 27.5], [146, 222], -5, "right");
    front(b, [x + 27.5, x + 55], [146, 222], -5, "left");
  }
  b.box("paint", [75, 105], [-5, BACK], [146, 222], { soft: 0.1 });
  front(b, [75, 105], [146, 222], -5, "left");

  // Window over the sink.
  b.box("sky", [-58, 58], [27.6, 28], [146, 226], { soft: 0 });
  b.box("white", [-64, 64], [22, BACK], [140, 144], { soft: 0.5 });
  b.box("white", [-64, -58], [25, BACK], [144, 232]);
  b.box("white", [58, 64], [25, BACK], [144, 232]);
  b.box("white", [-64, 64], [25, BACK], [226, 232]);
  b.box("white", [-2, 2], [25.5, BACK], [144, 226]);
  b.box("white", [-58, 58], [25.8, BACK], [192, 195]);

  // Cooker and hood.
  b.box("steel", [105.4, 164.6], [-30, 27], [8, 88.6], { soft: 0.6 });
  b.box("black", [109, 161], [-32, -29], [20, 66], { soft: 0.8 });
  b.cylinder("steel", 0.9, 46, 135, -36, 62, "x");
  for (const s of [-20, 20]) b.cylinder("steel", 0.6, 5, 135 + s, -33.5, 62, "y");
  for (let i = 0; i < 5; i++) b.cylinder("black", 2.1, 3, 115 + i * 10, -31, 77, "y");
  b.box("black", [106, 164], [-28, 26], [88.4, 89.4], { soft: 0.3 });
  for (const [x, y, r] of [
    [121, -14, 5],
    [149, -14, 4],
    [121, 12, 4],
    [149, 12, 5],
  ]) {
    b.cylinder("steel", r, 1.2, x, y, 90);
    b.cylinder("iron", r * 0.75, 1, x, y, 91);
    b.ring("iron", r + 3.5, 0.45, x, y, 92.4);
    b.box("iron", [x - r - 4, x + r + 4], [y - 0.4, y + 0.4], [92, 92.9]);
    b.box("iron", [x - 0.4, x + 0.4], [y - r - 4, y + r + 4], [92, 92.9]);
  }
  b.box("steel", [105, 165], [-20, BACK], [160, 168], { soft: 0.5 });
  b.box("steel", [122, 148], [4, BACK], [168, CEILING], { soft: 0.4 });

  // Fridge.
  b.box("steel", [169, 238], [-38, 27], [4, 72], { soft: 1 });
  b.box("steel", [169, 238], [-38, 27], [73, 188], { soft: 1 });
  b.box("black", [172, 235], [-34, 25], [0, 5]);
  b.cylinder("steel", 0.9, 60, 174, -42.5, 108);
  b.cylinder("steel", 0.9, 34, 174, -42.5, 50);
  for (const z of [82, 134, 36, 64]) b.cylinder("steel", 0.6, 5, 174, -40, z, "y");

  // Door on the far wall, behind the camera.
  b.box("white", [40, 46], [FRONT, FRONT + 3], [0, 212]);
  b.box("white", [132, 138], [FRONT, FRONT + 3], [0, 212]);
  b.box("white", [40, 138], [FRONT, FRONT + 3], [206, 212]);
  b.box("white", [46, 132], [FRONT, FRONT + 1], [0.5, 206]);
  for (const [z0, z1] of [
    [16, 92],
    [106, 194],
  ]) {
    for (const x0 of [54, 92]) b.box("white", [x0, x0 + 32], [FRONT, FRONT + 2], [z0, z1], { soft: 0.6 });
  }
  b.cylinder("steel", 1.1, 11, 121, FRONT + 5.5, 100, "x");
  b.cylinder("steel", 1.8, 5, 126, FRONT + 2.5, 100, "y");

  // Table and stools in the far corner.
  b.box("oak", [-225, -125], [-350, -280], [72, 75.5], { soft: 0.8 });
  for (const x of [-220, -134])
    for (const y of [-345, -289]) b.box("oak", [x, x + 4], [y, y + 4], [0, 72], { upright: true });
  for (const [x, y] of [
    [-190, -262],
    [-112, -316],
  ]) {
    b.cylinder("oak", 16, 3.5, x, y, 45);
    for (const [sx, sy] of [
      [-9, -9],
      [9, -9],
      [-9, 9],
      [9, 9],
    ]) {
      b.cylinder("iron", 1.1, 43.5, x + sx, y + sy, 21.7);
    }
  }

  // A few things on the worktop.
  b.box("birch", [-113, -85], [22, 24], [89, 129], { soft: 0.9, upright: true });
  b.spin(
    "clay",
    [
      [0, 0],
      [6, 0],
      [8, 14],
      [8.6, 14],
      [8.6, 16],
      [7.6, 16],
      [7, 13],
      [0, 13],
    ],
    -142,
    10,
    89,
  );
  for (let i = 0; i < 26; i++) {
    const angle = i * 2.4;
    const lean = 0.25 + random() * 0.75;
    const leaf = new RoundedBoxGeometry(2.4, 0.25, 16 + random() * 9, 2, 0.12);
    leaf.translate(0, 0, 10).rotateX(lean).rotateZ(angle).translate(-142, 10, 101);
    b.add("leaf", leaf);
  }
  b.spin(
    "white",
    [
      [0, 0],
      [5, 0],
      [5.6, 1],
      [5.6, 14],
      [5.1, 14],
      [5.1, 1.4],
      [0, 1.4],
    ],
    84,
    12,
    89,
  );
  for (let i = 0; i < 4; i++) {
    const spoon = new CylinderGeometry(0.5, 0.45, 25, 12).rotateX(Math.PI / 2).translate(0, 0, 13);
    spoon.rotateX(0.16).rotateZ(i * 1.6 + 0.4);
    b.add("spoon", spoon.translate(84, 12, 91));
  }
  b.spin(
    "steel",
    [
      [0, 0],
      [9, 0],
      [9.4, 1],
      [8.6, 12],
      [6, 17],
      [2, 18.5],
      [1.4, 20.5],
      [0, 20.8],
    ],
    149,
    12,
    93,
  );

  return b.build();
}

const PLAIN: Record<string, Material> = {
  white: new MeshStandardMaterial({ color: "#eceeec", roughness: 0.5 }),
  grout: new MeshStandardMaterial({ color: "#b9b7b0", roughness: 0.95 }),
  black: new MeshStandardMaterial({ color: "#0d0e10", roughness: 0.12 }),
  iron: new MeshStandardMaterial({ color: "#1d1e20", roughness: 0.6, metalness: 0.5 }),
  clay: new MeshStandardMaterial({ color: "#b0603d", roughness: 0.85 }),
  leaf: new MeshStandardMaterial({ color: "#3f7038", roughness: 0.55 }),
  spoon: new MeshStandardMaterial({ color: "#a87c4f", roughness: 0.7 }),
  sky: new MeshBasicMaterial({ color: "#e4f1fb" }),
};

export function Kitchen({ model }: { model: string }) {
  const { materials } = useGLTF(model);
  const pieces = useMemo(() => {
    const wall = materials.plaster.clone();
    wall.side = FrontSide;
    return buildKitchen().map(({ material, geometry }) => ({
      name: material,
      geometry,
      material: material === "wall" ? wall : (PLAIN[material] ?? materials[material]),
    }));
  }, [materials]);

  return (
    <group scale={0.025} rotation={[-Math.PI / 2, 0, 0]}>
      {pieces.map(({ name, geometry, material }) => (
        <mesh
          key={name}
          geometry={geometry}
          material={material}
          // Walls would block the key light, which comes from outside the room.
          castShadow={name !== "wall" && name !== "sky"}
          receiveShadow
        />
      ))}
    </group>
  );
}
