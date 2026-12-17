import { type Group, Mesh, type MeshStandardMaterial } from "three";
import type { Part } from "../trades/types";

const DRIP_SECONDS = 1.1;
const STREAM_SECONDS = 0.35;
const RAIN_SPEED = 5;

const clamp = (n: number) => Math.min(1, Math.max(0, n));

/** Moves one water part. `age` is the seconds since it appeared, or Infinity to skip to the end. */
export function moveWater(group: Group, part: Part, age: number) {
  const water = part.water!;
  switch (water.kind) {
    case "drip": {
      if (age === Infinity) return;
      // Each drip starts at its own moment, hangs for a bit, then drops.
      const t = (age / DRIP_SECONDS + part.position[0] * 40) % 1;
      group.position.y = -water.distance * Math.max(0, (t - 0.45) / 0.55) ** 2;
      return;
    }
    case "rain": {
      if (age !== Infinity) group.position.y = -((age * RAIN_SPEED) % water.loop);
      return;
    }
    case "stream": {
      // Runs down from the top, then its tail falls away when it stops.
      const running = clamp(age / STREAM_SECONDS);
      const stopped = water.seconds === undefined ? 0 : clamp((age - water.seconds) / STREAM_SECONDS);
      group.visible = stopped < 1;
      group.scale.y = Math.max(0.001, running ** 2 - stopped ** 2);
      group.position.y = -(part.size ?? 0) * stopped ** 2;
      if (age !== Infinity) group.rotation.y = age * 8;
      return;
    }
    case "fill": {
      const t = clamp(age / water.seconds);
      const width = water.from + (1 - water.from) * t;
      group.position.y = water.rise * t;
      group.scale.set(width, 1, width);
      if (age === Infinity) return;
      group.traverse((child) => {
        if (child instanceof Mesh)
          (child.material as MeshStandardMaterial).normalMap?.offset.set(age * 0.05, age * 0.035);
      });
    }
  }
}
