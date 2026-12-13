import * as THREE from 'three';

function canvas2d(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width; canvas.height = height;
  return [canvas, canvas.getContext('2d')];
}

function texture(canvas) {
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  return map;
}

export function createLiveOledScreen() {
  const [canvas, ctx] = canvas2d(1024, 384);
  const map = texture(canvas);
  const material = new THREE.MeshStandardMaterial({
    name: 'Live MOSS OLED phosphor', color: '#010407', emissive: '#D9Faff',
    emissiveMap: map, emissiveIntensity: 1.4, roughness: 0.3, metalness: 0.05,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(0.0482, 0.0162), material);
  mesh.name = 'LIVE_OLED_550W';
  mesh.position.set(0.036, 0.089, 0.02535);
  let lastFrame = -1;
  function update(elapsedSec) {
    if (elapsedSec - lastFrame < 1 / 24) return;
    lastFrame = elapsedSec;
    const W = canvas.width, H = canvas.height, t = elapsedSec;
    ctx.fillStyle = '#01070B'; ctx.fillRect(0, 0, W, H);
    const glow = ctx.createLinearGradient(0, 0, W, H);
    glow.addColorStop(0, 'rgba(10,65,75,.20)'); glow.addColorStop(1, 'rgba(0,8,14,0)');
    ctx.fillStyle = glow; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = '#185563'; ctx.lineWidth = 2; ctx.strokeRect(13, 13, W - 26, H - 26);
    ctx.fillStyle = '#68F2FF'; ctx.font = '600 31px monospace';
    ctx.fillText('UEG // 550W QUANTUM CORE', 38, 58);
    ctx.fillStyle = '#25B8C9'; ctx.font = '22px monospace';
    ctx.fillText('MOSS OS v5.50', 39, 94);
    ctx.textAlign = 'right'; ctx.fillText(`UPLINK ${String(Math.floor(t) % 10000).padStart(4, '0')}`, 981, 58);
    ctx.fillText('BEIJING // UEG-SC', 981, 94); ctx.textAlign = 'left';
    ctx.strokeStyle = '#123D47'; ctx.lineWidth = 1;
    for (let y = 124; y <= 260; y += 34) { ctx.beginPath(); ctx.moveTo(38, y); ctx.lineTo(671, y); ctx.stroke(); }
    ctx.shadowColor = '#1CE8FF'; ctx.shadowBlur = 12; ctx.strokeStyle = '#52EEFF'; ctx.lineWidth = 3;
    ctx.beginPath();
    for (let x = 38; x <= 671; x++) {
      const p = (x - 38) / 633;
      const y = 192 + Math.sin(p * 31 + t * 2.3) * 32 + Math.sin(p * 79 - t * 3.7) * 13 + Math.sin(p * 9 + t) * 18;
      if (x === 38) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke(); ctx.shadowBlur = 0;
    for (let i = 0; i < 19; i++) {
      const level = 35 + (Math.sin(t * 2.1 + i * 1.73) * 0.5 + 0.5) * 105;
      ctx.fillStyle = i > 14 ? '#A2F8FF' : '#20B9CC';
      ctx.fillRect(715 + i * 14, 266 - level, 8, level);
    }
    ctx.fillStyle = '#63E9F5'; ctx.font = '23px monospace';
    ctx.fillText('TEMP 36.4°C  SYNC 99.98%  QUBITS 8192', 39, 310);
    ctx.fillStyle = '#24808C'; ctx.font = '16px monospace';
    ctx.fillText('QUANTUM COHERENCE // NOMINAL     •     AUTHORIZED PERSONNEL ONLY', 39, 344);
    ctx.fillStyle = 'rgba(0,0,0,.18)';
    for (let y = 0; y < H; y += 4) ctx.fillRect(0, y, W, 1);
    const scan = (t * 80) % H;
    ctx.fillStyle = 'rgba(90,240,255,.035)'; ctx.fillRect(0, scan, W, 18);
    map.needsUpdate = true;
  }
  update(0);
  return { mesh, update };
}

function decal(width, height, position, rotationY, painter) {
  const [canvas, ctx] = canvas2d(2048, Math.max(96, Math.round(2048 * height / width)));
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  painter(ctx, canvas.width, canvas.height);
  const material = new THREE.MeshStandardMaterial({
    map: texture(canvas), transparent: true, alphaTest: 0.025, depthWrite: false,
    roughness: 0.55, metalness: 0, polygonOffset: true, polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, height), material);
  mesh.position.set(...position); mesh.rotation.y = rotationY; mesh.renderOrder = 3;
  return mesh;
}

const ink = (ctx, color = '#DCE5E9') => {
  ctx.fillStyle = color; ctx.strokeStyle = color; ctx.textBaseline = 'middle';
  ctx.font = '600 29px monospace';
};
const centered = (ctx, text, x, y) => { ctx.textAlign = 'center'; ctx.fillText(text, x, y); };
const localX = (cadMillimetres, width) => -cadMillimetres * 0.001 / width + 0.5;

export function createStencilDecals() {
  const group = new THREE.Group(); group.name = 'INDUSTRIAL_SILKSCREEN';
  group.add(decal(0.132, 0.0065, [0, 0.1092, 0.02836], 0, (ctx, W, H) => {
    ink(ctx); ctx.font = '600 27px monospace'; ctx.textAlign = 'left';
    ctx.fillText('UEG // UNITED EARTH GOVERNMENT', 24, H * 0.43);
    ctx.textAlign = 'right'; ctx.fillText('MODEL 550W // SN-2075-CN-04', W - 24, H * 0.43);
    ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(24, H * 0.82); ctx.lineTo(W - 24, H * 0.82); ctx.stroke();
    for (let x = 24; x < W - 24; x += 52) ctx.fillRect(x, H * 0.72, 1, H * 0.19);
  }));
  group.add(decal(0.132, 0.0052, [0, 0.0445, 0.02836], 0, (ctx, W, H) => {
    ink(ctx); ctx.font = '600 27px monospace'; ctx.textAlign = 'left';
    ctx.fillText('OPTICAL TURRET // CLASS-4 SENSOR', 25, H * 0.5);
    ink(ctx, '#ECA014'); ctx.textAlign = 'right';
    ctx.fillText('▼ THERMAL INTAKE — DO NOT OBSTRUCT ▼', W - 25, H * 0.5);
  }));
  group.add(decal(0.056, 0.0022, [0.036, 0.0499, 0.0246], 0, (ctx, W, H) => {
    ctx.fillStyle = 'rgba(12, 16, 22, 0.85)';
    ctx.fillRect(0, 0, W, H);
    ink(ctx, '#F5FAFF'); ctx.font = '700 68px monospace';
    const labels = [[16, 'GAIN'], [30, 'FREQ'], [42.5, 'SYS'], [51.5, 'BUS'], [60.5, 'ARM']];
    for (const [x, text] of labels) centered(ctx, text, (0.5 + (x * 0.001 - 0.036) / 0.056) * W, H * 0.54);
  }));
  group.add(decal(0.132, 0.007, [0, 0.1065, -0.02836], Math.PI, (ctx, W, H) => {
    ink(ctx, '#ECA014'); ctx.font = '600 29px monospace';
    centered(ctx, 'CAUTION: HIGH-RPM EXHAUST', localX(-32, 0.132) * W, H * 0.43);
    ink(ctx); centered(ctx, 'QUANTUM CORE BAY // 550W-CELL', localX(37, 0.132) * W, H * 0.43);
    ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(30, H * 0.8); ctx.lineTo(W - 30, H * 0.8); ctx.stroke();
  }));
  group.add(decal(0.120, 0.0032, [0, 0.0185, -0.02496], Math.PI, (ctx, W, H) => {
    ink(ctx); ctx.font = '600 42px monospace';
    const labels = [[-44, 'GX16-PWR'], [-22, 'GX16-DAT'], [4, 'Q-BUS 1'], [22, 'Q-BUS 2'], [46, 'GND']];
    for (const [x, text] of labels) centered(ctx, text, localX(x, 0.120) * W, H * 0.52);
  }));
  return group;
}
