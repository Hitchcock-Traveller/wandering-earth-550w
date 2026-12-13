import * as THREE from 'three';
import { WebGLPathTracer, PhysicalCamera } from 'three-gpu-pathtracer';
import { GenerateMeshBVHWorker } from 'three-mesh-bvh/worker';
import { tracedMaterial, cloneTracedModel } from './ptmaterials.js';

export class PathTraceMode {
  constructor({ renderer, model, floor, oled, decals, moods, camera, controls, status }) {
    this.renderer = renderer;
    this.realtimeCamera = camera;
    this.controls = controls;
    this.moods = moods;
    this.status = status;
    this.ready = false;
    this.active = false;
    this.prewarming = false;
    this.frameMs = 0;
    this.lastAdapt = 0; this.lastRender = 0; this.tileMs = 0; this.probePixel = new Float32Array(4);
    this.adaptStable = 0; this.adaptDone = false; this.probes = 0;
    this.scale = 0.5;
    this.scene = new THREE.Scene();
    this.scene.environment = null;
    this.camera = new PhysicalCamera(32, camera.aspect, 0.005, 20);
    this.camera.fStop = 5.6;
    this.model = cloneTracedModel(model);
    this.scene.add(this.model);
    const ptFloor = floor.clone();
    ptFloor.material = tracedMaterial(floor.material);
    this.scene.add(ptFloor);
    const ptOled = oled.clone();
    ptOled.material = tracedMaterial(oled.material);
    this.scene.add(ptOled);
    this.depthScene = new THREE.Scene();
    this.depthScene.add(model.clone(true), floor.clone());
    this.depthScene.overrideMaterial = new THREE.MeshBasicMaterial({ colorWrite: false });
    this.decalScene = new THREE.Scene();
    this.decalScene.add(decals.clone(true));
    this.decalScene.add(new THREE.AmbientLight('#E6F2FF', 1.5));
    const decalKey = new THREE.DirectionalLight('#FFFFFF', 1.8);
    decalKey.position.set(-0.2, 0.35, 0.3);
    this.decalScene.add(decalKey);
    this.presentTarget = new THREE.WebGLRenderTarget(1, 1, {
      type: THREE.HalfFloatType, depthBuffer: false,
      minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter,
    });
    this.presentTarget.texture.colorSpace = THREE.LinearSRGBColorSpace;
    this.tracer = new WebGLPathTracer(renderer);
    this.tracer.setBVHWorker(new GenerateMeshBVHWorker());
    Object.assign(this.tracer, {
      bounces: 5, transmissiveBounces: 5, renderDelay: 0, minSamples: 1,
      fadeDuration: 0, dynamicLowRes: true, rasterizeScene: false,
      renderScale: this.scale, renderToCanvas: false,
    });
    this.tracer.renderToCanvasCallback = (target, r, quad) => this.present(target, r, quad);
    this.makeRig();
    this.copyCamera();
    this.resize();
  }

  get texture() { return this.presentTarget.texture; }
  get spp() { return this.ready ? Math.floor(this.tracer.samples) : 0; }

  makeRig() {
    this.rects = Array.from({ length: 3 }, () => {
      const light = new THREE.RectAreaLight('#FFFFFF', 1, 0.3, 0.22);
      light.lookAt(0, 0.065, 0);
      this.scene.add(light);
      return light;
    });
    this.rects[0].position.set(-0.18, 0.36, 0.24);
    this.rects[1].position.set(0.23, 0.2, -0.19);
    this.rects[2].position.set(0.2, 0.08, 0.25);
    for (const light of this.rects) light.lookAt(0, 0.065, 0);
    this.sun = new THREE.DirectionalLight('#FFFFFF', 0.4);
    this.sun.position.set(-0.18, 0.36, 0.24);
    this.sun.target.position.set(0, 0.065, 0);
    this.scene.add(this.sun, this.sun.target);
    this.mossLight = new THREE.PointLight('#FF1226', 0.08, 0.14, 2);
    this.mossLight.position.set(-0.028, 0.076, 0.0365);
    this.oledLight = new THREE.PointLight('#1CE8FF', 0.026, 0.09, 2);
    this.oledLight.position.set(0.036, 0.089, 0.031);
    this.scene.add(this.mossLight, this.oledLight);
  }

  async prepare(mood) {
    this.status.textContent = '光追预热 · 构建 BVH';
    this.setMood(mood);
    await this.tracer.setSceneAsync(this.scene, this.camera, {
      onProgress: (progress) => {
        this.status.textContent = `光追预热 · BVH ${Math.round(progress * 100)}%`;
      },
    });
    this.ready = true;
    this.prewarming = !this.active;
    this.tracer.renderToCanvas = this.active;
    this.status.textContent = this.active ? '光追 · 编译着色器' : '光追预热 · 编译着色器';
  }

  setMood(name) {
    const mood = this.moods[name];
    if (!mood) return;
    this.scene.background = new THREE.Color(mood.bg);
    const data = [mood.key, mood.rim, mood.fill];
    this.rects.forEach((light, index) => {
      light.color.set(data[index][0]);
      light.intensity = data[index][1] * 2.4;
    });
    this.sun.color.set(mood.key[0]);
    this.sun.intensity = name === 'clean_lightbox' ? 0.65 : 0.35;
    if (this.ready) {
      this.tracer.updateLights();
      this.tracer.updateEnvironment();
    }
  }

  setActive(active) {
    this.active = active;
    this.tracer.renderToCanvas = active && this.ready;
    if (active && this.ready) {
      this.prewarming = false;
      this.tracer.reset();
      this.status.textContent = '光追 · 累积采样';
    }
  }

  copyCamera() {
    const source = this.realtimeCamera;
    const moved = this.camera.position.distanceToSquared(source.position) > 1e-12
      || this.camera.quaternion.angleTo(source.quaternion) > 1e-6
      || this.camera.fov !== source.fov || this.camera.aspect !== source.aspect;
    this.camera.position.copy(source.position);
    this.camera.quaternion.copy(source.quaternion);
    this.camera.fov = source.fov;
    this.camera.aspect = source.aspect;
    this.camera.near = source.near;
    this.camera.far = source.far;
    this.camera.focusDistance = source.position.distanceTo(this.controls.target);
    this.camera.updateProjectionMatrix();
    return moved;
  }

  prewarm() {
    if (!this.ready || !this.prewarming || this.active) return;
    this.tracer.renderToCanvas = false;
    this.tracer.renderSample();
    if (this.spp >= 1) {
      this.prewarming = false;
      this.status.textContent = '光追就绪';
    }
  }

  // The library draws its low-resolution motion preview straight onto the bound target, so every
  // sample runs with the present target bound and cleared to the backdrop; the full-resolution
  // frame reaches the same target through present().
  trace() {
    const renderer = this.renderer, previous = renderer.getRenderTarget();
    renderer.setRenderTarget(this.presentTarget);
    renderer.setClearColor(this.scene.background, 1);
    renderer.clear(true, false, false);
    this.tracer.renderSample();
    renderer.setRenderTarget(previous);
  }

  // Adaptive resolution from the GPU time of one tile. The queue is drained first and the tile is timed behind a
  // synchronous read-back: frame intervals are pinned by the display rate and gl.finish() does not block here.
  adapt(now) {
    if (this.adaptDone || this.spp < 24 || now - this.lastAdapt < 3000 || this.tracer.isCompiling) return;
    this.lastAdapt = now;
    const read = () => this.renderer.readRenderTargetPixels(this.tracer.target, 0, 0, 1, 1, this.probePixel);
    read();
    const start = performance.now();
    this.trace();
    read();
    this.probes += 1;
    const tile = performance.now() - start;
    this.tileMs = this.tileMs ? this.tileMs * 0.5 + tile * 0.5 : tile;
    const next = this.tileMs > 30 && this.scale > 0.15 ? Math.max(0.15, this.scale / 2)
      : this.tileMs < 2 && this.scale < 1 ? Math.min(1, this.scale * 2) : this.scale;
    if (next === this.scale) {
      // Every reading stalls the GPU queue: two in-band readings in a row end the probing.
      this.adaptDone = ++this.adaptStable >= 2;
      return;
    }
    this.adaptStable = 0;
    this.scale = next;
    this.tileMs = 0;
    this.tracer.renderScale = next;
    this.tracer.reset();
  }

  render() {
    if (!this.ready || !this.active) return;
    if (this.copyCamera()) this.tracer.updateCamera();
    this.tracer.renderToCanvas = true;
    const start = performance.now();
    this.frameMs = this.lastRender ? this.frameMs * 0.8 + (start - this.lastRender) * 0.2 : 16.7;
    this.lastRender = start;
    this.trace();
    this.adapt(start);
    this.status.textContent = this.tracer.isCompiling
      ? '光追 · 首次编译中' : `光追 · ${this.spp} SPP · ${Math.round(this.scale * 100)}% · ${this.frameMs.toFixed(0)}ms`;
  }

  present(target, renderer, quad) {
    const previousTarget = renderer.getRenderTarget();
    const previousColorSpace = renderer.outputColorSpace;
    const previousAutoClear = renderer.autoClear;
    if (quad.material.toneMapped) {
      quad.material.toneMapped = false;
      quad.material.needsUpdate = true;
    }
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
    renderer.autoClear = false;
    renderer.setRenderTarget(this.presentTarget);
    quad.render(renderer);
    renderer.setRenderTarget(previousTarget);
    renderer.outputColorSpace = previousColorSpace;
    renderer.autoClear = previousAutoClear;
  }

  overlayDecals() {
    const renderer = this.renderer;
    const previousAutoClear = renderer.autoClear;
    renderer.setRenderTarget(null);
    renderer.autoClear = false;
    renderer.clearDepth();
    renderer.render(this.depthScene, this.realtimeCamera);
    renderer.render(this.decalScene, this.realtimeCamera);
    renderer.autoClear = previousAutoClear;
  }

  resize() {
    const size = this.renderer.getDrawingBufferSize(new THREE.Vector2());
    this.presentTarget.setSize(size.x, size.y);
    this.adaptDone = false;
    this.adaptStable = 0;
  }
}
