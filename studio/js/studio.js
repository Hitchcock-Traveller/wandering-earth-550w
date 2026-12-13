import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { TexturePass } from 'three/addons/postprocessing/TexturePass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { generateBoxUVs, buildMaterialUpgrade, createStudioFloorMaterial } from './textures.js';
import { createLiveOledScreen, createStencilDecals } from './decals.js';
import { PathTraceMode } from './pathtrace.js';
import { initGallery } from './gallery.js';

const $ = (s) => document.querySelector(s);
const canvas = $('#stage'), scene = new THREE.Scene();
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const camera = new THREE.PerspectiveCamera(32, innerWidth / innerHeight, 0.005, 20);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true; controls.dampingFactor = 0.065; controls.minDistance = 0.075;
controls.maxDistance = 1.5; controls.maxPolarAngle = Math.PI * 0.495; controls.autoRotateSpeed = 0.55;
const composer = new EffectComposer(renderer), renderPass = new RenderPass(scene, camera);
composer.addPass(renderPass);
const texturePass = new TexturePass(); texturePass.enabled = false; composer.addPass(texturePass);
const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.22, 0.32, 1.15);
composer.addPass(bloom); composer.addPass(new OutputPass());
const pmrem = new THREE.PMREMGenerator(renderer), environments = new Map();
const VIEWS = {
  hero: [[0.245, 0.185, 0.355], [0, 0.071, 0]],
  moss_macro: [[-0.014, 0.088, 0.168], [-0.028, 0.076, 0.027]],
  controls: [[0.068, 0.084, 0.178], [0.036, 0.071, 0.025]],
  rear: [[-0.235, 0.18, -0.35], [0, 0.069, -0.006]],
  top: [[0.025, 0.46, 0.075], [0, 0.054, 0]],
};
const MOODS = {
  studio_hero: { bg: '#070B10', env: '#030507', exposure: 1, envPower: 0.8, key: ['#EAF4FF', 3.8], rim: ['#8DE8FF', 2.6], fill: ['#FFC58F', 0.7], boxes: [['#EAF5FF', 8, [0, 4, 2], [4, 2, 1]], ['#7ADFFF', 5, [4, 1, -2], [1, 3, 1]], ['#FFB877', 3, [-3, 0, 2], [2, 2, 1]]] },
  ueg_lab: { bg: '#061018', env: '#03101A', exposure: 0.92, envPower: 0.85, key: ['#B8E8FF', 3.1], rim: ['#42D9FF', 4], fill: ['#4B72A8', 0.45], boxes: [['#9EE8FF', 7, [0, 4, 0], [1, 4, 1]], ['#36CFFF', 8, [-4, 1, -2], [1, 4, 1]], ['#D7F5FF', 4, [3, 2, 3], [2, 1, 1]]] },
  mars_dust: { bg: '#100A07', env: '#100704', exposure: 0.95, envPower: 0.72, key: ['#FFD0A0', 2.8], rim: ['#FF8738', 3.5], fill: ['#8EA6C8', 0.3], boxes: [['#FFC28A', 8, [-2, 4, 2], [3, 2, 1]], ['#FF7028', 7, [4, 1, -2], [1, 3, 1]], ['#829BC0', 2, [-3, 1, 2], [2, 2, 1]]] },
  clean_lightbox: { bg: '#626C75', env: '#6F7880', exposure: 0.9, envPower: 1.05, key: ['#FFFFFF', 4.1], rim: ['#E6F2FF', 2.2], fill: ['#FFFFFF', 1.25], boxes: [['#FFFFFF', 10, [0, 4, 1], [4, 4, 1]], ['#EDF6FF', 7, [-4, 1, 1], [3, 4, 1]], ['#FFFFFF', 6, [4, 0, -1], [3, 3, 1]]] },
};
let modelLoaded = false, presented = 0, meshCount = 0, triangleCount = 0, errorCount = 0;
let transition = null, currentView = 'hero', currentMood = 'studio_hero', pulseEnabled = true;
let mode = 'realtime', pathTracing = null, model = null, decals = null;
const originalError = console.error.bind(console);
console.error = (...args) => { errorCount++; originalError(...args); };
addEventListener('error', () => errorCount++); addEventListener('unhandledrejection', () => errorCount++);

function makeEnvironment(name) {
  if (environments.has(name)) return environments.get(name);
  const mood = MOODS[name], env = new THREE.Scene(); env.background = new THREE.Color(mood.env);
  for (const [color, power, position, scale] of mood.boxes) {
    const material = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide });
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), material);
    panel.position.set(...position); panel.scale.set(...scale); panel.lookAt(0, 0, 0); env.add(panel);
  }
  const target = pmrem.fromScene(env, 0.035); environments.set(name, target);
  env.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
  return target;
}
const rig = new THREE.Group(); scene.add(rig);
const key = new THREE.DirectionalLight('#FFFFFF', 3.8), rim = new THREE.DirectionalLight('#8DE8FF', 2.6);
const fill = new THREE.DirectionalLight('#FFC58F', 0.7), hemi = new THREE.HemisphereLight('#B9D6E8', '#16100D', 0.35);
key.position.set(-0.18, 0.36, 0.24); rim.position.set(0.23, 0.2, -0.19); fill.position.set(0.2, 0.08, 0.25);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 4;
Object.assign(key.shadow.camera, { left: -0.22, right: 0.22, top: 0.22, bottom: -0.22, near: 0.01, far: 1.2 });
key.shadow.bias = -0.000025; key.shadow.normalBias = 0.00012;
for (const light of [key, rim, fill]) { light.target.position.set(0, 0.065, 0); rig.add(light, light.target); }
rig.add(hemi);
const mossLight = new THREE.PointLight('#FF1226', 0.11, 0.14, 2); mossLight.position.set(-0.028, 0.076, 0.0365);
const oledLight = new THREE.PointLight('#1CE8FF', 0.026, 0.09, 2); oledLight.position.set(0.036, 0.089, 0.031);
scene.add(mossLight, oledLight);
function setMood(name) {
  if (!MOODS[name]) return;
  currentMood = name; const m = MOODS[name]; scene.background = new THREE.Color(m.bg);
  scene.environment = makeEnvironment(name).texture; scene.environmentIntensity = m.envPower;
  for (const [light, data] of [[key, m.key], [rim, m.rim], [fill, m.fill]]) { light.color.set(data[0]); light.intensity = data[1]; }
  hemi.intensity = name === 'clean_lightbox' ? 0.7 : 0.35;
  renderer.toneMappingExposure = m.exposure; $('#exposure').value = m.exposure;
  document.querySelectorAll('[data-mood]').forEach((b) => b.classList.toggle('active', b.dataset.mood === name));
  pathTracing?.setMood(name);
}
function setView(name, instant = false) {
  if (!VIEWS[name]) return;
  currentView = name; const [position, target] = VIEWS[name];
  if (instant) {
    transition = null; camera.position.set(...position); controls.target.set(...target); controls.update();
  } else {
    transition = { start: performance.now(), from: camera.position.clone(), fromTarget: controls.target.clone(), to: new THREE.Vector3(...position), toTarget: new THREE.Vector3(...target) };
  }
  document.querySelectorAll('[data-view]').forEach((b) => b.classList.toggle('active', b.dataset.view === name));
}
function setMode(next) {
  if (!['realtime', 'pathtrace'].includes(next)) return;
  mode = next;
  document.querySelectorAll('[data-mode]').forEach((b) => b.classList.toggle('active', b.dataset.mode === mode));
  $('#pulse').disabled = mode === 'pathtrace';
  $('#pulse').title = mode === 'pathtrace' ? '光追模式暂停脉冲以保持累积采样' : '';
  pathTracing?.setActive(mode === 'pathtrace');
  if (mode === 'realtime') $('#pt-status').textContent = pathTracing?.ready ? '光追就绪' : '光追预热中';
}
controls.addEventListener('start', () => { transition = null; });
setView('hero', true); setMood('studio_hero');

const floor = new THREE.Mesh(generateBoxUVs(new THREE.PlaneGeometry(4, 4), 24), createStudioFloorMaterial(renderer));
floor.rotation.x = -Math.PI / 2; floor.position.y = 0; floor.receiveShadow = true; scene.add(floor);
function contactShadow() {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 640;
  const ctx = c.getContext('2d');
  for (const [x, y] of [[285, 235], [739, 235], [285, 405], [739, 405]]) {
    const g = ctx.createRadialGradient(x, y, 5, x, y, 105);
    g.addColorStop(0, 'rgba(0,0,0,.8)'); g.addColorStop(0.35, 'rgba(0,0,0,.38)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.fillRect(x - 110, y - 110, 220, 220);
  }
  const mat = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, opacity: 0.75, toneMapped: false });
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(0.22, 0.137), mat);
  plane.rotation.x = -Math.PI / 2; plane.position.y = 0.0001; return plane;
}
scene.add(contactShadow());
const upgradeMaterial = buildMaterialUpgrade(renderer), oled = createLiveOledScreen();
async function loadModel() {
  try {
    const gltf = await new GLTFLoader().loadAsync('/glb/moss_550w_pro_hq.glb', (e) => {
      if (e.total) $('#load-status').textContent = `LOADING CAD // ${Math.round(e.loaded / e.total * 100)}%`;
    });
    gltf.scene.traverse((mesh) => {
      if (!mesh.isMesh) return;
      mesh.geometry = generateBoxUVs(mesh.geometry, 48); upgradeMaterial(mesh);
      const isGlass = Boolean(mesh.material?.transparent);
      mesh.castShadow = !isGlass; mesh.receiveShadow = !isGlass;
      if (isGlass) mesh.renderOrder = 4;
      meshCount++; triangleCount += mesh.geometry.getAttribute('position').count / 3;
    });
    model = gltf.scene; decals = createStencilDecals();
    scene.add(model, oled.mesh, decals); modelLoaded = true;
    $('#load-status').textContent = 'CALIBRATING OPTICS // 003 FRAMES';
  } catch (error) { console.error(error); $('#load-status').textContent = `CAD LOAD FAILED // ${error.message}`; }
}
function preparePathTracing() {
  pathTracing = new PathTraceMode({ renderer, model, floor, oled: oled.mesh, decals, moods: MOODS, camera, controls, status: $('#pt-status') });
  texturePass.map = pathTracing.texture;
  pathTracing.setActive(mode === 'pathtrace');
  pathTracing.prepare(currentMood).catch((error) => {
    console.warn('Path tracer initialization failed', error);
    $('#pt-status').textContent = '光追初始化失败';
  });
}
function renderFrame() {
  const traced = mode === 'pathtrace' && pathTracing?.ready;
  renderPass.enabled = !traced; texturePass.enabled = Boolean(traced);
  if (traced) pathTracing.render();
  composer.render();
  if (traced) pathTracing.overlayDecals();
}
function resize() {
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight);
  pathTracing?.resize();
}
addEventListener('resize', resize);
for (const button of document.querySelectorAll('[data-view]')) button.addEventListener('click', () => setView(button.dataset.view));
for (const button of document.querySelectorAll('[data-mood]')) button.addEventListener('click', () => setMood(button.dataset.mood));
for (const button of document.querySelectorAll('[data-mode]')) button.addEventListener('click', () => setMode(button.dataset.mode));
$('#turntable').addEventListener('change', (e) => { controls.autoRotate = e.target.checked; });
$('#pulse').addEventListener('change', (e) => { pulseEnabled = e.target.checked; });
$('#exposure').addEventListener('input', (e) => { renderer.toneMappingExposure = Number(e.target.value); });
$('#bloom').addEventListener('input', (e) => { bloom.strength = Number(e.target.value); });
$('#panel-toggle').addEventListener('click', () => $('#panel').classList.toggle('collapsed'));
$('#save').addEventListener('click', () => {
  const button = $('#save'); button.disabled = true; button.textContent = 'RENDERING 2K…';
  const w = innerWidth, h = innerHeight, ratio = renderer.getPixelRatio(), aspect = camera.aspect;
  renderer.setPixelRatio(1); renderer.setSize(2560, 1440, false); composer.setPixelRatio(1); composer.setSize(2560, 1440);
  camera.aspect = 2560 / 1440; camera.updateProjectionMatrix(); pathTracing?.resize();
  if (mode === 'pathtrace' && pathTracing?.ready) {
    pathTracing.render();
    for (let i = 0; i < 24 && pathTracing.spp < 4; i++) pathTracing.render();
  }
  renderFrame();
  canvas.toBlob((blob) => {
    if (blob) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `UEG-550W-${currentMood}-${currentView}-2K.png`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }
    renderer.setPixelRatio(ratio); renderer.setSize(w, h); composer.setPixelRatio(ratio); composer.setSize(w, h);
    camera.aspect = aspect; camera.updateProjectionMatrix(); pathTracing?.resize(); button.disabled = false; button.textContent = 'SAVE 2K PNG';
  }, 'image/png');
});
window.__setView = setView; window.__setMood = setMood; window.__setMode = setMode; window.__studioReady = false;
window.__getDiagnostics = () => {
  const gl = renderer.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info');
  return {
    ready: window.__studioReady, meshCount, triangleCount, consoleErrorCount: errorCount,
    webglRenderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
    mood: currentMood, view: currentView, mode, sppIssued: mode === 'pathtrace' ? pathTracing?.spp || 0 : 0,
    ptFrameMs: pathTracing?.frameMs || 0, renderScale: pathTracing?.scale || 0.5, ptTileMs: pathTracing?.tileMs || 0, ptSettled: Boolean(pathTracing?.adaptDone), ptProbes: pathTracing?.probes || 0,
    turntable: controls.autoRotate, pulse: pulseEnabled, bloomStrength: bloom.strength, exposure: renderer.toneMappingExposure,
  };
};
const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const t = clock.getElapsedTime(), pulse = pulseEnabled && mode === 'realtime' ? 1 + Math.sin(t * 1.7) * 0.08 + Math.sin(t * 3.9) * 0.025 : 1;
  for (const mat of upgradeMaterial.pulseMaterials) mat.emissiveIntensity = 1.75 * pulse;
  mossLight.intensity = 0.08 * pulse;
  if (mode === 'realtime') { oled.update(t); pathTracing?.prewarm(); }
  if (transition) {
    const p = Math.min((performance.now() - transition.start) / 1150, 1), e = p * p * p * (p * (p * 6 - 15) + 10);
    camera.position.lerpVectors(transition.from, transition.to, e); controls.target.lerpVectors(transition.fromTarget, transition.toTarget, e);
    if (p === 1) transition = null;
  }
  controls.update(); renderFrame();
  if (modelLoaded && ++presented === 3) { window.__studioReady = true; $('#loading').classList.add('done'); preparePathTracing(); }
}
initGallery(); setMode('realtime'); loadModel(); animate();
