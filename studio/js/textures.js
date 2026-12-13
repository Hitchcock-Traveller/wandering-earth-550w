import * as THREE from 'three';

const TAU = Math.PI * 2;
const fract = (x) => x - Math.floor(x);
const hash = (x, y, seed) => fract(Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453);
const smooth = (t) => t * t * (3 - 2 * t);

function noise(x, y, cells, size, seed) {
  const px = x * cells / size, py = y * cells / size;
  const ix = Math.floor(px), iy = Math.floor(py), fx = smooth(fract(px)), fy = smooth(fract(py));
  const h = (a, b) => hash((a + cells) % cells, (b + cells) % cells, seed);
  const a = h(ix, iy) * (1 - fx) + h(ix + 1, iy) * fx;
  const b = h(ix, iy + 1) * (1 - fx) + h(ix + 1, iy + 1) * fx;
  return a * (1 - fy) + b * fy;
}

/** Dominant-face box UVs in metres. Indexed CAD is expanded to preserve hard-face projections. */
export function generateBoxUVs(geometry, uvScale = 48) {
  const g = geometry.index ? geometry.toNonIndexed() : geometry;
  const p = g.getAttribute('position');
  const uv = new Float32Array(p.count * 2);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const ab = new THREE.Vector3(), ac = new THREE.Vector3(), n = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
    ab.subVectors(b, a); ac.subVectors(c, a); n.crossVectors(ab, ac).normalize();
    const ax = Math.abs(n.x), ay = Math.abs(n.y), az = Math.abs(n.z);
    const axis = ax > ay && ax > az ? 'x' : ay > az ? 'y' : 'z';
    for (let j = 0; j < 3; j++) {
      const v = [a, b, c][j];
      const u = axis === 'x' ? v.z : v.x;
      const w = axis === 'y' ? v.z : v.y;
      uv[(i + j) * 2] = u * uvScale;
      uv[(i + j) * 2 + 1] = w * uvScale;
    }
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  if (!g.getAttribute('normal')) g.computeVertexNormals();
  return g;
}

function makeTexture(canvas, renderer, srgb = false) {
  const t = new THREE.CanvasTexture(canvas);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function surfaceMaps(renderer, kind, roughness, seed, size = 512) {
  const albedo = document.createElement('canvas'), rough = document.createElement('canvas');
  const normal = document.createElement('canvas');
  for (const c of [albedo, rough, normal]) c.width = c.height = size;
  const ac = albedo.getContext('2d'), rc = rough.getContext('2d'), nc = normal.getContext('2d');
  const ai = ac.createImageData(size, size), ri = rc.createImageData(size, size);
  const ni = nc.createImageData(size, size), height = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const i = y * size + x, k = i * 4, rnd = hash(x, y, seed);
    const fine = noise(x, y, 96, size, seed + 1), broad = noise(x, y, 7, size, seed + 2);
    let h = rnd * 0.55 + fine * 0.45, v = 0.88 + h * 0.11;
    if (kind === 'brushed' || kind === 'hairline') {
      const line = hash(0, y, seed), long = noise(x, y, 12, size, seed + 5);
      h = line * 0.52 + long * 0.28 + rnd * 0.20;
      v = 0.76 + line * 0.20 + Math.sin(x / size * TAU * 9) * 0.025;
    } else if (kind === 'pebble') {
      h = fine * 0.74 + rnd * 0.26; v = 0.82 + h * 0.16;
    } else if (kind === 'slate') {
      h = broad * 0.42 + fine * 0.25 + rnd * 0.33;
      v = 0.74 + broad * 0.15 + rnd * 0.08;
    } else if (kind === 'bead') {
      const scuff = hash(Math.floor(x / 48), Math.floor(y / 3), seed + 8) > 0.992 ? 0.12 : 0;
      h = rnd * 0.38 + fine * 0.50 + scuff; v = 0.82 + h * 0.14 - scuff * 0.25;
    }
    height[i] = h;
    const shade = Math.round(THREE.MathUtils.clamp(v, 0, 1) * 255);
    ai.data[k] = ai.data[k + 1] = ai.data[k + 2] = shade; ai.data[k + 3] = 255;
    const r = Math.round(THREE.MathUtils.lerp(roughness[0], roughness[1], h) * 255);
    ri.data[k] = ri.data[k + 1] = ri.data[k + 2] = r; ri.data[k + 3] = 255;
  }
  const strength = kind === 'pebble' ? 3.2 : kind === 'hairline' ? 1.15 : 2.0;
  const h = (x, y) => height[((y + size) % size) * size + ((x + size) % size)];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const k = (y * size + x) * 4;
    const sx = h(x + 1, y - 1) + 2 * h(x + 1, y) + h(x + 1, y + 1) - h(x - 1, y - 1) - 2 * h(x - 1, y) - h(x - 1, y + 1);
    const sy = h(x - 1, y + 1) + 2 * h(x, y + 1) + h(x + 1, y + 1) - h(x - 1, y - 1) - 2 * h(x, y - 1) - h(x + 1, y - 1);
    const v = new THREE.Vector3(-sx * strength, -sy * strength, 1).normalize();
    ni.data[k] = (v.x * 0.5 + 0.5) * 255; ni.data[k + 1] = (v.y * 0.5 + 0.5) * 255;
    ni.data[k + 2] = (v.z * 0.5 + 0.5) * 255; ni.data[k + 3] = 255;
  }
  ac.putImageData(ai, 0, 0); rc.putImageData(ri, 0, 0); nc.putImageData(ni, 0, 0);
  return { map: makeTexture(albedo, renderer, true), roughnessMap: makeTexture(rough, renderer), normalMap: makeTexture(normal, renderer) };
}

export function buildMaterialUpgrade(renderer) {
  const cache = new Map();
  const maps = {
    grain: surfaceMaps(renderer, 'bead', [0.30, 0.48], 11),
    stipple: surfaceMaps(renderer, 'pebble', [0.42, 0.58], 23),
    brush: surfaceMaps(renderer, 'brushed', [0.18, 0.34], 37, 1024),
    hairline: surfaceMaps(renderer, 'hairline', [0.10, 0.20], 41, 1024),
    copper: surfaceMaps(renderer, 'brushed', [0.16, 0.28], 53),
    gold: surfaceMaps(renderer, 'hairline', [0.13, 0.15], 59),
    rubber: surfaceMaps(renderer, 'pebble', [0.82, 0.96], 67),
    amber: surfaceMaps(renderer, 'brushed', [0.24, 0.40], 79),
  };
  const physical = (name, color, extra = {}, texture) => {
    const material = new THREE.MeshPhysicalMaterial({ name, color, ...(texture ? maps[texture] : {}), ...extra });
    if (material.roughnessMap) material.roughness = 1;
    return material;
  };
  const factories = {
    'Anodized gunmetal chassis': () => physical('Anodized gunmetal chassis', '#2A323D', { metalness: 0.88, roughness: 0.4, clearcoat: 0.12, normalScale: new THREE.Vector2(0.48, 0.48) }, 'grain'),
    'Hard-anodized satin black armor': () => physical('Hard-anodized satin black armor', '#15181E', { metalness: 0.55, roughness: 0.5, normalScale: new THREE.Vector2(0.4, 0.4) }, 'stipple'),
    'Bead-blasted aerospace titanium': () => physical('Bead-blasted aerospace titanium', '#A8B2BC', { metalness: 0.96, roughness: 0.26, anisotropy: 0.65, anisotropyRotation: Math.PI / 2, normalScale: new THREE.Vector2(0.34, 0.18) }, 'brush'),
    'Machined stainless steel': () => physical('Machined stainless steel', '#E4EAF0', { metalness: 1, roughness: 0.15, anisotropy: 0.45, normalScale: new THREE.Vector2(0.22, 0.12) }, 'hairline'),
    'CNC copper heatsink': () => physical('CNC copper heatsink', '#D67E44', { metalness: 0.98, roughness: 0.22, anisotropy: 0.55, normalScale: new THREE.Vector2(0.28, 0.16) }, 'copper'),
    'Gold-plated electrical contacts': () => physical('Gold-plated electrical contacts', '#F0C04A', { metalness: 1, roughness: 0.14, ...maps.gold, normalScale: new THREE.Vector2(0.12, 0.08) }),
    'Matte elastomer rubber': () => physical('Matte elastomer rubber', '#16181C', { metalness: 0, roughness: 0.9, sheen: 0.35, sheenColor: new THREE.Color('#73808C'), normalScale: new THREE.Vector2(0.85, 0.85) }, 'rubber'),
    'Industrial caution amber': () => physical('Industrial caution amber', '#ECA014', { metalness: 0.12, roughness: 0.32, clearcoat: 0.65, clearcoatRoughness: 0.2, normalScale: new THREE.Vector2(0.18, 0.1) }, 'amber'),
    'Optical sapphire lens dome': () => physical('Optical sapphire lens dome', '#D8EEFF', { opacity: 0.11, roughness: 0.015, metalness: 0.04, clearcoat: 1, clearcoatRoughness: 0.01, reflectivity: 1, iridescence: 0.72, iridescenceIOR: 1.38, iridescenceThicknessRange: [120, 420], envMapIntensity: 2.0, transparent: true, depthWrite: false }),
    'Smoked OLED cover glass': () => physical('Smoked OLED cover glass', '#A8D8EE', { opacity: 0.12, roughness: 0.025, metalness: 0.04, clearcoat: 1, clearcoatRoughness: 0.02, iridescence: 0.25, iridescenceIOR: 1.3, envMapIntensity: 1.8, transparent: true, depthWrite: false }),
    'MOSS luminous crimson': () => physical('MOSS luminous crimson', '#CC081C', { emissive: '#FF1428', emissiveIntensity: 1.75, roughness: 0.1, metalness: 0.2, clearcoat: 1 }),
    'Telemetry cyan HUD': () => physical('Telemetry cyan HUD', '#1CE8FF', { emissive: '#1CE8FF', emissiveIntensity: 2.2, roughness: 0.25 }),
    'Status green LED': () => physical('Status green LED', '#20F068', { emissive: '#20F068', emissiveIntensity: 2.6, roughness: 0.2 }),
  };
  function upgradeMaterial(mesh) {
    const convert = (old) => {
      const factory = factories[old.name];
      if (!factory) { console.warn(`Unmapped CAD material: ${old.name}`); return old; }
      if (!cache.has(old.name)) {
        const material = factory();
        cache.set(old.name, material);
        if (old.name === 'MOSS luminous crimson') upgradeMaterial.pulseMaterials.push(material);
      }
      return cache.get(old.name);
    };
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(convert) : convert(mesh.material);
    return mesh;
  }
  upgradeMaterial.pulseMaterials = [];
  return upgradeMaterial;
}

export function createStudioFloorMaterial(renderer) {
  return new THREE.MeshPhysicalMaterial({
    name: 'Architectural brushed slate', color: '#252B31', metalness: 0.16,
    ...surfaceMaps(renderer, 'slate', [0.48, 0.68], 101, 1024),
    normalScale: new THREE.Vector2(0.32, 0.32), clearcoat: 0.08, clearcoatRoughness: 0.55,
  });
}
