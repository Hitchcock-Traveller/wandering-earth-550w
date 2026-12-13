// Path-trace material variants: the tracer ignores alpha/opacity, so glass becomes physical transmission.

const GLASS = {
  'Optical sapphire lens dome': { ior: 1.77, roughness: 0.015, thickness: 0.0015 },
  'Smoked OLED cover glass': { ior: 1.52, roughness: 0.03, thickness: 0.0006 },
};

export function tracedMaterial(source) {
  const material = source.clone();
  const glass = GLASS[source.name];
  material.transparent = false;
  material.opacity = 1;
  material.alphaTest = 0;
  material.alphaMap = null;
  material.depthWrite = true;
  if (glass) {
    material.color.set(source.name.includes('sapphire') ? '#EAF6FF' : '#D5EBF5');
    material.metalness = 0;
    material.transmission = 1;
    material.ior = glass.ior;
    material.roughness = glass.roughness;
    material.thickness = glass.thickness;
    material.iridescence = 0;
    material.clearcoat = 0.25;
    material.envMapIntensity = 1;
  }
  return material;
}

export function cloneTracedModel(model) {
  const clone = model.clone(true);
  clone.traverse((object) => {
    if (!object.isMesh) return;
    object.material = Array.isArray(object.material)
      ? object.material.map(tracedMaterial) : tracedMaterial(object.material);
    object.castShadow = false;
    object.receiveShadow = false;
    object.renderOrder = 0;
  });
  return clone;
}
