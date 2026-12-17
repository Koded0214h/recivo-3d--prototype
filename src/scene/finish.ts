import { type Material, MeshPhysicalMaterial, type MeshStandardMaterial } from "three";

const done = new WeakMap<Material, Material>();

/** Finishes a model file can't describe: clear glass, coated lenses, and print that stays sharp at an angle. */
export function finish(material: Material): Material {
  const ready = done.get(material);
  if (ready) return ready;
  const finished = make(material as MeshStandardMaterial);
  done.set(material, finished);
  return finished;
}

function make(material: MeshStandardMaterial): Material {
  switch (material.name) {
    case "cover_glass":
    case "sapphire":
      return clearGlass();
    case "lens_glass":
      return lens("#05070d", 300);
    case "lens_deep":
      return lens("#0a0616", 420);
  }
  for (const map of [material.map, material.normalMap, material.roughnessMap]) if (map) map.anisotropy = 8;
  return material;
}

/** You see through it, but what it reflects stays at full strength, more so at an angle. */
function clearGlass() {
  const glass = new MeshPhysicalMaterial({
    color: "#000000",
    roughness: 0.03,
    transparent: true,
    opacity: 0.05,
    premultipliedAlpha: true,
    depthWrite: false,
  });
  glass.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      "#include <premultiplied_alpha_fragment>",
      `float edge = pow(1. - saturate(dot(normalize(vViewPosition), normal)), 4.);
       // Windows and lamps would burn out to a white patch.
       gl_FragColor.rgb /= 1. + max(gl_FragColor.r, max(gl_FragColor.g, gl_FragColor.b));
       gl_FragColor.a = clamp(opacity + edge * .6, 0., 1.);`,
    );
  };
  return glass;
}

/** The thin coating that gives a camera lens its purple-green shine. */
function lens(color: string, coating: number) {
  return new MeshPhysicalMaterial({
    color,
    roughness: 0.03,
    clearcoat: 1,
    clearcoatRoughness: 0.01,
    iridescence: 1,
    iridescenceIOR: 2.1,
    iridescenceThicknessMinimum: coating,
    iridescenceThicknessMaximum: coating,
  });
}
