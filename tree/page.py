"""Generate autonomous living Three.js tree viewer with real textures and sound.

Embeds tree/tree.glb as a base64 data URI so tree/index.html works offline
(file://) and on GitHub Pages, featuring:
  - Packed procedural wood bark and serrated veined leaf textures
  - Autonomous shifting random wind and sweeping gusts (zero manual sliders)
  - Real-time per-leaf lifecycle (baby lime -> full green -> yellow -> orange -> fall -> regrow)
  - Wind-swept ground cleanup (fallen leaves blow away during strong gusts)
  - Procedural Web Audio wind + rustling leaf soundscape

Run with:
    uv run python tree/page.py
"""

import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent


def data_uri(name):
    encoded = base64.b64encode((HERE / name).read_bytes()).decode("ascii")
    return f"data:model/gltf-binary;base64,{encoded}"


TEMPLATE = r"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Tree - Playing with Blender using AI</title>
    <link rel="icon" href="../favicon.ico" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link
      href="https://fonts.googleapis.com/css2?family=Cardo:wght@400;700&display=swap"
      rel="stylesheet"
    />
    <script type="importmap">
      {
        "imports": {
          "three": "https://unpkg.com/three@0.170.0/build/three.module.js",
          "three/addons/": "https://unpkg.com/three@0.170.0/examples/jsm/"
        }
      }
    </script>
    <style>
      :root {
        --bg: #181a1f;
        --panel-2: rgba(46, 50, 58, 0.86);
        --text: #ece9e2;
        --accent: #e8b337;
      }
      html[data-theme="light"] {
        --bg: #eceae4;
        --panel-2: rgba(244, 242, 236, 0.92);
        --text: #22252a;
      }
      * { box-sizing: border-box; }
      html, body {
        margin: 0;
        height: 100%;
        overflow: hidden;
        background: var(--bg);
        color: var(--text);
        font-family: "Cardo", Georgia, serif;
        -webkit-font-smoothing: antialiased;
        transition: background 0.3s ease, color 0.3s ease;
      }
      #viewport {
        position: fixed;
        inset: 0;
        width: 100vw;
        height: 100dvh;
        display: block;
        outline: none;
      }
      .hud-top {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        z-index: 10;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: clamp(1rem, 2.8vw, 1.85rem) clamp(1.15rem, 3.2vw, 2.35rem);
        pointer-events: none;
      }
      .hud-right {
        display: flex;
        align-items: center;
        gap: 0.5rem;
      }
      .nav-pill,
      .pill-btn {
        pointer-events: auto;
        appearance: none;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 0.45rem 0.95rem;
        border: none;
        border-radius: 999px;
        background: var(--panel-2);
        backdrop-filter: blur(10px);
        color: var(--text);
        font-family: inherit;
        font-size: 0.88rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        text-decoration: none;
        transition: opacity 0.2s ease, background 0.2s ease;
      }
      .nav-pill:hover, .pill-btn:hover { opacity: 0.88; }
      .pill-btn.active {
        background: color-mix(in srgb, var(--accent) 30%, var(--panel-2));
      }
    </style>
  </head>
  <body>
    <canvas id="viewport" aria-label="Interactive autonomous wind-reactive tree"></canvas>

    <header class="hud-top">
      <a class="nav-pill" href="../index.html" aria-label="Back to home">Back</a>
      <div class="hud-right">
        <button type="button" class="pill-btn" id="sound-btn" aria-pressed="false">Sound &mdash; Off</button>
        <button type="button" class="pill-btn" id="theme-toggle" aria-pressed="false">Light</button>
      </div>
    </header>

    <script type="module">
      import * as THREE from "three";
      import { OrbitControls } from "three/addons/controls/OrbitControls.js";
      import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
      import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";

      const MODEL_URI = "__MODEL_URI__";
      const TEX_SIZE = 128;
      const MAX_FALLING = 460;

      const canvas = document.getElementById("viewport");
      const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.06;

      const scene = new THREE.Scene();

      const camera = new THREE.PerspectiveCamera(30.22, window.innerWidth / window.innerHeight, 0.1, 80);
      camera.position.set(5.95, 7.05, 8.75);

      const controls = new OrbitControls(camera, canvas);
      controls.target.set(0, 2.25, 0);
      controls.enableDamping = true;
      controls.dampingFactor = 0.07;
      controls.minDistance = 2.5;
      controls.maxDistance = 22.0;
      controls.maxPolarAngle = Math.PI * 0.495;
      controls.update();

      const hemiLight = new THREE.HemisphereLight(0xeef4ff, 0x8e8474, 1.28);
      scene.add(hemiLight);

      const sunLight = new THREE.DirectionalLight(0xfff4e2, 2.35);
      sunLight.position.set(8.0, 10.5, 6.2);
      sunLight.castShadow = true;
      sunLight.shadow.mapSize.set(2048, 2048);
      sunLight.shadow.camera.near = 1.0;
      sunLight.shadow.camera.far = 30.0;
      sunLight.shadow.camera.left = -4.2;
      sunLight.shadow.camera.right = 4.2;
      sunLight.shadow.camera.top = 5.5;
      sunLight.shadow.camera.bottom = -1.5;
      sunLight.shadow.bias = -0.0005;
      scene.add(sunLight);
      scene.add(sunLight.target);
      sunLight.target.position.set(0, 2.2, 0);

      // Front & ground-bounce fill so shadowed inner branches show warm wood detail
      const fillLight = new THREE.DirectionalLight(0xc8dcf6, 0.85);
      fillLight.position.set(-4.5, 1.4, 5.5);
      scene.add(fillLight);

      const groundBounce = new THREE.DirectionalLight(0xf0e6d2, 0.58);
      groundBounce.position.set(3.5, -3.2, 4.5);
      scene.add(groundBounce);

      const groundGeo = new THREE.CircleGeometry(6.5, 64);
      groundGeo.rotateX(-Math.PI / 2);
      const groundMat = new THREE.ShadowMaterial({ opacity: 0.28 });
      const groundMesh = new THREE.Mesh(groundGeo, groundMat);
      groundMesh.position.y = 0.003;
      groundMesh.receiveShadow = true;
      groundMesh.renderOrder = 1;
      scene.add(groundMesh);

      // Shared 2D value noise for organic soil patches, pebbles, and grass meadows
      const hash2 = (ix, iy) => {
        const n = Math.sin(ix * 127.1 + iy * 311.7) * 43758.5453;
        return n - Math.floor(n);
      };
      const noise2 = (px, py) => {
        const ix = Math.floor(px), iy = Math.floor(py);
        const fx = px - ix, fy = py - iy;
        const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
        const a = hash2(ix, iy), b = hash2(ix + 1, iy);
        const e = hash2(ix, iy + 1), f = hash2(ix + 1, iy + 1);
        return (a * (1 - sx) + b * sx) * (1 - sy) + (e * (1 - sx) + f * sx) * sy;
      };
      const fbm2 = (px, py) =>
        0.55 * noise2(px, py) + 0.30 * noise2(px * 2.3 + 4.1, py * 2.3 - 1.7) + 0.15 * noise2(px * 5.1 - 2.3, py * 5.1 + 3.4);

      const smoothstep = (e0, e1, v) => {
        const t = Math.max(0, Math.min(1, (v - e0) / (e1 - e0)));
        return t * t * (3 - 2 * t);
      };
      const SOIL_RADIUS = 3.05;
      const patchField = (wx, wz) => fbm2(wx * 1.05 + 3.0, wz * 1.05 + 3.0);
      const hueField = (wx, wz) => fbm2(wx * 0.85 - 2.1, wz * 0.85 + 5.3);
      const outerBoundary = (wx, wz) => {
        const ang = Math.atan2(wz, wx);
        const lobe =
          0.40 * Math.sin(ang * 2.0 + 0.55)
          + 0.28 * Math.cos(ang * 3.0 - 1.15)
          + 0.16 * Math.sin(ang * 5.0 + 2.1);
        const nEdge = (fbm2(wx * 0.85 - 4.2, wz * 0.85 + 2.8) - 0.5) * 1.15;
        return Math.max(1.22, Math.min(2.78, 1.98 + lobe + nEdge));
      };

      // Continuous uneven ground: dark brown-black earth pockets blended into lush grass turf
      function makeSoilTexture() {
        const size = 512;
        const c = document.createElement("canvas");
        c.width = size;
        c.height = size;
        const ctx = c.getContext("2d");
        const img = ctx.createImageData(size, size);
        const d = img.data;
        const half = size * 0.5;

        for (let y = 0; y < size; y++) {
          for (let x = 0; x < size; x++) {
            const dx = (x - half) / half;
            const dy = (y - half) / half;
            const wx = dx * SOIL_RADIUS;
            const wz = dy * SOIL_RADIUS;
            const rWorld = Math.hypot(wx, wz);
            const fbm = fbm2(x * 0.025, y * 0.025);
            const fine = noise2(x * 0.14, y * 0.14);
            const micro = noise2(x * 0.42 + 7.1, y * 0.42 - 3.9);
            const edgeR = outerBoundary(wx, wz);
            const rn = rWorld / (edgeR + 0.16 * (fbm - 0.5));
            const alpha = rn >= 0.98 ? 0 : (rn <= 0.58 ? 1 : Math.pow(1 - (rn - 0.58) / 0.40, 1.4));

            // Warm brown-black loamy earth base with subtle mineral grit
            const grit = micro > 0.78 ? 14 : 0;
            const sR = 42 + fbm * 22 + fine * 10 + grit;
            const sG = 28 + fbm * 15 + fine * 7 + grit;
            const sB = 18 + fbm * 10 + fine * 5 + grit * 0.7;

            // Continuous turf undertone aligned pixel-for-pixel with grass & soil patches
            const pN = patchField(wx, wz);
            const hN = hueField(wx, wz);
            const rootMask = smoothstep(0.22, 0.40, rWorld);
            const edgeFade = 1.0 - smoothstep(0.68, 0.92, rn);
            const turfCov = smoothstep(0.35, 0.45, pN) * rootMask * edgeFade;

            const tDeepR = 38, tDeepG = 68, tDeepB = 22;
            const tLawnR = 58, tLawnG = 94, tLawnB = 28;
            const tYelR = 96, tYelG = 116, tYelB = 38;
            let tR, tG, tB;
            if (hN > 0.55) {
              const u = smoothstep(0.55, 0.85, hN);
              tR = tLawnR + (tYelR - tLawnR) * u;
              tG = tLawnG + (tYelG - tLawnG) * u;
              tB = tLawnB + (tYelB - tLawnB) * u;
            } else {
              const u = smoothstep(0.25, 0.55, hN);
              tR = tDeepR + (tLawnR - tDeepR) * u;
              tG = tDeepG + (tLawnG - tDeepG) * u;
              tB = tDeepB + (tLawnB - tDeepB) * u;
            }
            const tMul = 0.84 + fine * 0.24 + micro * 0.08;
            tR *= tMul;
            tG *= tMul;
            tB *= tMul;

            const idx = (y * size + x) * 4;
            d[idx] = Math.round(sR + (tR - sR) * turfCov);
            d[idx + 1] = Math.round(sG + (tG - sG) * turfCov);
            d[idx + 2] = Math.round(sB + (tB - sB) * turfCov);
            d[idx + 3] = Math.round(alpha * 250);
          }
        }
        ctx.putImageData(img, 0, 0);
        const tex = new THREE.CanvasTexture(c);
        tex.colorSpace = THREE.SRGBColorSpace;
        return tex;
      }

      const soilGeo = new THREE.CircleGeometry(SOIL_RADIUS, 64);
      soilGeo.rotateX(-Math.PI / 2);
      const soilMat = new THREE.MeshStandardMaterial({
        map: makeSoilTexture(),
        transparent: true,
        depthWrite: false,
        roughness: 0.96,
        metalness: 0.0,
      });
      const soilMesh = new THREE.Mesh(soilGeo, soilMat);
      soilMesh.position.y = 0.001;
      soilMesh.receiveShadow = true;
      scene.add(soilMesh);

      // Pebbles and weathered stones embedded in the dark soil & bare clearings
      const pebbleBase = new THREE.IcosahedronGeometry(1.0, 1);
      const pPos = pebbleBase.attributes.position;
      for (let i = 0; i < pPos.count; i++) {
        const vx = pPos.getX(i), vy = pPos.getY(i), vz = pPos.getZ(i);
        const bump = 0.84 + 0.24 * Math.sin(vx * 3.7 + vy * 2.3) * Math.cos(vz * 4.1 - vx * 1.9);
        pPos.setXYZ(i, vx * bump, vy * bump * 0.52, vz * bump * 0.88);
      }
      pebbleBase.computeVertexNormals();
      const pebbleMat = new THREE.MeshStandardMaterial({
        roughness: 0.88,
        metalness: 0.04,
      });
      const STONE_COUNT = 105;
      const stoneMesh = new THREE.InstancedMesh(pebbleBase, pebbleMat, STONE_COUNT);
      stoneMesh.castShadow = true;
      stoneMesh.receiveShadow = true;
      const stoneColors = [0x787065, 0x5a534a, 0x8c8276, 0x686158, 0x46413b, 0x9a9083];
      const stoneList = [];
      const stDummy = new THREE.Object3D();
      const stCol = new THREE.Color();
      let sCount = 0;
      for (let i = 0; i < 620 && sCount < STONE_COUNT; i++) {
        const a = hash2(i * 3.1, 7.2) * Math.PI * 2;
        const r = 0.26 + Math.pow(hash2(i * 1.7, 19.3), 0.72) * 2.25;
        const sx = Math.cos(a) * r;
        const sz = Math.sin(a) * r;
        const edgeR = outerBoundary(sx, sz);
        if (r > edgeR * 0.94) continue;
        // Favor bare soil pockets, root hollows, and exposed outer soil bays
        const patchVal = patchField(sx, sz);
        if (patchVal > 0.44 && (r / edgeR) < 0.72 && i < 480) continue;
        const size = (sCount < 22 ? 0.042 : 0.014) + hash2(i * 5.3, 2.9) * (sCount < 22 ? 0.042 : 0.024);
        stDummy.position.set(sx, size * 0.24, sz);
        stDummy.rotation.set((hash2(i, 1) - 0.5) * 0.35, hash2(i, 2) * 6.28, (hash2(i, 3) - 0.5) * 0.35);
        stDummy.scale.set(size * (0.9 + hash2(i, 4) * 0.5), size, size * (0.85 + hash2(i, 5) * 0.45));
        stDummy.updateMatrix();
        stoneMesh.setMatrixAt(sCount, stDummy.matrix);
        stCol.setHex(stoneColors[sCount % stoneColors.length]);
        stoneMesh.setColorAt(sCount, stCol);
        stoneList.push({ x: sx, z: sz, r: size * 1.18 });
        sCount++;
      }
      stoneMesh.count = sCount;
      stoneMesh.instanceMatrix.needsUpdate = true;
      if (stoneMesh.instanceColor) stoneMesh.instanceColor.needsUpdate = true;
      scene.add(stoneMesh);

      // Multi-blade curved 3D grass tuft builder with upward-blended normals for continuous shading
      function buildGrassTuftGeo(blades) {
        const pos = [];
        const nrm = [];
        const uv = [];
        const idx = [];
        const fracs = [0.0, 0.34, 0.68, 1.0];
        let vBase = 0;

        for (const b of blades) {
          const cy = Math.cos(b.yaw), sy = Math.sin(b.yaw);
          for (let s = 0; s < 3; s++) {
            const f = fracs[s];
            const hw = b.halfW * (1.0 - f * 0.72);
            const h = f * b.hMul;
            const fwd = b.arch * Math.pow(f, 1.65) + b.tilt * f;

            for (const side of [-1, 1]) {
              const lx = side * hw;
              const lz = fwd;
              const wx = b.ox + lx * cy + lz * sy;
              const wz = b.oz - lx * sy + lz * cy;
              pos.push(wx, h, wz);
              const nx = sy * 0.22, ny = 0.96, nz = cy * 0.22;
              const nl = Math.hypot(nx, ny, nz);
              nrm.push(nx / nl, ny / nl, nz / nl);
              uv.push(side < 0 ? 0 : 1, f);
            }
          }
          // Tapered blade tip
          const tipZ = b.arch + b.tilt;
          pos.push(b.ox + tipZ * sy, b.hMul, b.oz + tipZ * cy);
          const tnx = sy * 0.18, tny = 0.97, tnz = cy * 0.18;
          const tnl = Math.hypot(tnx, tny, tnz);
          nrm.push(tnx / tnl, tny / tnl, tnz / tnl);
          uv.push(0.5, 1.0);

          idx.push(
            vBase + 0, vBase + 1, vBase + 2,
            vBase + 1, vBase + 3, vBase + 2,
            vBase + 2, vBase + 3, vBase + 4,
            vBase + 3, vBase + 5, vBase + 4,
            vBase + 4, vBase + 5, vBase + 6
          );
          vBase += 7;
        }

        const geo = new THREE.BufferGeometry();
        geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
        geo.setAttribute("normal", new THREE.Float32BufferAttribute(nrm, 3));
        geo.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
        geo.setIndex(idx);
        return geo;
      }

      const carpetTuftGeo = buildGrassTuftGeo([
        { ox: -0.018, oz: -0.012, yaw: 0.25, tilt: 0.04, halfW: 0.025, hMul: 0.92, arch: 0.065 },
        { ox:  0.020, oz: -0.010, yaw: 1.82, tilt: 0.05, halfW: 0.023, hMul: 1.04, arch: 0.080 },
        { ox:  0.012, oz:  0.020, yaw: 3.38, tilt: 0.03, halfW: 0.024, hMul: 0.84, arch: 0.055 },
        { ox: -0.016, oz:  0.018, yaw: 4.92, tilt: 0.04, halfW: 0.022, hMul: 0.98, arch: 0.072 },
      ]);

      const meadowTuftGeo = buildGrassTuftGeo([
        { ox: -0.012, oz: -0.008, yaw: 0.35, tilt: 0.08, halfW: 0.017, hMul: 0.95, arch: 0.145 },
        { ox:  0.014, oz:  0.004, yaw: 2.45, tilt: 0.10, halfW: 0.016, hMul: 1.06, arch: 0.175 },
        { ox: -0.002, oz:  0.014, yaw: 4.55, tilt: 0.07, halfW: 0.015, hMul: 0.86, arch: 0.125 },
      ]);

      const grassMat = new THREE.MeshStandardMaterial({
        side: THREE.DoubleSide,
        roughness: 0.78,
        metalness: 0.0,
      });

      // Live GPU per-leaf lifecycle texture (RGBA: R=scale, G=colorAge, B=droop, A=attached)
      const leafTexData = new Uint8Array(TEX_SIZE * TEX_SIZE * 4);
      const leafTex = new THREE.DataTexture(leafTexData, TEX_SIZE, TEX_SIZE, THREE.RGBAFormat);
      leafTex.minFilter = THREE.NearestFilter;
      leafTex.magFilter = THREE.NearestFilter;
      leafTex.flipY = false;
      leafTex.needsUpdate = true;

      const windUniforms = {
        uTime: { value: 0.0 },
        uWindSpeed: { value: 0.55 },
        uWindDir: { value: new THREE.Vector2(0.82, 0.57) },
        uSunDir: { value: new THREE.Vector3(8.0, 10.5, 6.2).normalize() },
        uLeafTex: { value: leafTex },
        uCursorPos: { value: new THREE.Vector3(99, 0, 99) },
        uCursorVel: { value: new THREE.Vector2(0, 0) },
        uCursorStrength: { value: 0.0 },
      };

      function attachGrassShader(mat) {
        mat.customProgramCacheKey = () => "living_grass_v2";
        mat.onBeforeCompile = (shader) => {
          shader.uniforms.uTime = windUniforms.uTime;
          shader.uniforms.uWindSpeed = windUniforms.uWindSpeed;
          shader.uniforms.uWindDir = windUniforms.uWindDir;
          shader.uniforms.uCursorPos = windUniforms.uCursorPos;
          shader.uniforms.uCursorVel = windUniforms.uCursorVel;
          shader.uniforms.uCursorStrength = windUniforms.uCursorStrength;

          shader.vertexShader = `
            uniform float uTime;
            uniform float uWindSpeed;
            uniform vec2 uWindDir;
            uniform vec3 uCursorPos;
            uniform vec2 uCursorVel;
            uniform float uCursorStrength;
            varying float vGrassTip;
          ` + shader.vertexShader;

          shader.vertexShader = shader.vertexShader.replace(
            "#include <begin_vertex>",
            `#include <begin_vertex>
             vec3 gOrigin = vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]);
             float hFrac = clamp(uv.y, 0.0, 1.0);
             vGrassTip = hFrac;
             float bend = hFrac * hFrac;
             vec2 wPos = gOrigin.xz + position.xz;
             float gWave = sin(dot(wPos, uWindDir) * 1.45 - uTime * (2.5 + uWindSpeed * 2.1) + wPos.x * 2.4);
             vec2 gDisp = uWindDir * (bend * (0.042 * uWindSpeed + 0.038 * (gWave * 0.5 + 0.5) * uWindSpeed));

             float dCur = distance(gOrigin.xz, uCursorPos.xz);
             float curMask = exp(-(dCur * dCur) / 0.55) * uCursorStrength;
             vec2 pushAway = dCur > 0.01 ? normalize(gOrigin.xz - uCursorPos.xz) : vec2(0.0);
             gDisp += (uCursorVel * 0.14 + pushAway * 0.10) * curMask * bend;

             transformed.xz += gDisp;
             transformed.y -= 0.22 * dot(gDisp, gDisp);`
          );

          shader.fragmentShader = "varying float vGrassTip;\n" + shader.fragmentShader;
          shader.fragmentShader = shader.fragmentShader.replace(
            "#include <color_fragment>",
            `#include <color_fragment>
             diffuseColor.rgb *= mix(0.74, 1.24, vGrassTip);`
          );
        };
      }
      attachGrassShader(grassMat);

      const gDummy = new THREE.Object3D();
      const gCol = new THREE.Color();
      const cLawn = new THREE.Color(0x527a2c);
      const cYellowGreen = new THREE.Color(0x8fa63d);
      const cDeepGreen = new THREE.Color(0x3a5d22);
      const cStraw = new THREE.Color(0xb2a246);

      function grassSampleInfo(gx, gz, seedIdx) {
        const r = Math.hypot(gx, gz);
        if (r < 0.22) return null;
        const edgeR = outerBoundary(gx, gz);
        const rn = r / edgeR;
        if (rn > 0.94) return null;

        const pN = patchField(gx, gz);
        if (pN < 0.37) return null;
        for (const st of stoneList) {
          if (Math.hypot(gx - st.x, gz - st.z) < st.r * 1.15) return null;
        }
        const borderCov = smoothstep(0.37, 0.47, pN) * smoothstep(0.22, 0.36, r) * (1.0 - smoothstep(0.68, 0.94, rn));
        if (borderCov < 0.06) return null;

        const hueMix = hueField(gx, gz);
        const spk = hash2(seedIdx * 13.7, 4.9);
        if (hueMix > 0.55) {
          const u = smoothstep(0.55, 0.85, hueMix);
          gCol.copy(cLawn).lerp(cYellowGreen, u * 0.82 + 0.14 * spk);
          if (spk > 0.84) gCol.lerp(cStraw, 0.36);
        } else {
          const u = smoothstep(0.25, 0.55, hueMix);
          gCol.copy(cDeepGreen).lerp(cLawn, u * 0.85 + 0.15 * spk);
        }
        return { borderCov, pN, rn };
      }

      // Layer 1: Continuous short lawn turf carpet spanning uneven bays & capes
      const CARPET_MAX = 5600;
      const carpetMesh = new THREE.InstancedMesh(carpetTuftGeo, grassMat, CARPET_MAX);
      carpetMesh.receiveShadow = true;
      carpetMesh.castShadow = false;
      let cIdx = 0;
      const GOLDEN_ANG = 2.39996323;
      const TOTAL_SPIRAL = 7800;
      for (let i = 0; i < TOTAL_SPIRAL && cIdx < CARPET_MAX; i++) {
        const frac = (i + 0.5) / TOTAL_SPIRAL;
        const rad = Math.sqrt(0.22 * 0.22 + frac * (2.74 * 2.74 - 0.22 * 0.22));
        const ang = i * GOLDEN_ANG;
        const jx = (hash2(i * 1.7, 3.1) - 0.5) * 0.045;
        const jz = (hash2(i * 2.9, 6.7) - 0.5) * 0.045;
        const gx = Math.cos(ang) * rad + jx;
        const gz = Math.sin(ang) * rad + jz;

        const info = grassSampleInfo(gx, gz, i + 100);
        if (!info) continue;
        // Thin trailing tufts along uneven outer outline
        const edgeKeep = info.rn > 0.72 ? 1.0 - (info.rn - 0.72) / 0.22 : 1.0;
        if (hash2(i * 4.3, 1.9) > edgeKeep) continue;

        const h = (0.030 + hash2(i * 2.9, 5.1) * 0.036) * (0.45 + 0.55 * info.borderCov);
        const wScale = 0.85 + hash2(i * 3.7, 8.3) * 0.35;
        gDummy.position.set(gx, 0.0, gz);
        gDummy.rotation.set(
          (hash2(i, 11.1) - 0.5) * 0.14,
          hash2(i * 9.7, 3.3) * Math.PI * 2,
          (hash2(i, 14.3) - 0.5) * 0.14
        );
        gDummy.scale.set(wScale, h, wScale);
        gDummy.updateMatrix();
        carpetMesh.setMatrixAt(cIdx, gDummy.matrix);
        carpetMesh.setColorAt(cIdx, gCol);
        cIdx++;
      }
      carpetMesh.count = cIdx;
      carpetMesh.instanceMatrix.needsUpdate = true;
      if (carpetMesh.instanceColor) carpetMesh.instanceColor.needsUpdate = true;
      scene.add(carpetMesh);

      // Layer 2 & 3: Medium meadow drifts + tall sweeping grass blades (1,500 x 3-blade tufts = 4,500 blades)
      const MEADOW_MAX = 1500;
      const meadowMesh = new THREE.InstancedMesh(meadowTuftGeo, grassMat, MEADOW_MAX);
      meadowMesh.receiveShadow = true;
      meadowMesh.castShadow = false;
      let mIdx = 0;

      // Medium lush meadow drifts
      for (let i = 0; i < 2300 && mIdx < 1200; i++) {
        const a = hash2(i * 1.43, 27.1) * Math.PI * 2;
        const rad = 0.26 + Math.sqrt(hash2(i * 2.81, 35.9)) * 2.15;
        const gx = Math.cos(a) * rad, gz = Math.sin(a) * rad;
        const info = grassSampleInfo(gx, gz, 5000 + i);
        if (!info || info.pN < 0.43) continue;

        const drift = smoothstep(0.42, 0.68, info.pN);
        const h = (0.072 + hash2(i * 3.3, 9.1) * 0.068) * (0.65 + 0.35 * drift) * info.borderCov;
        const wScale = 0.85 + hash2(i * 4.1, 2.2) * 0.30;
        gDummy.position.set(gx, 0.0, gz);
        gDummy.rotation.set(
          (hash2(i, 15.1) - 0.5) * 0.16,
          hash2(i * 7.3, 5.9) * Math.PI * 2,
          (hash2(i, 17.7) - 0.5) * 0.16
        );
        gDummy.scale.set(wScale, h, wScale);
        gDummy.updateMatrix();
        meadowMesh.setMatrixAt(mIdx, gDummy.matrix);
        meadowMesh.setColorAt(mIdx, gCol);
        mIdx++;
      }

      // Tall sweeping grass blades nestled near roots & outer swells
      for (let t = 0; t < 36 && mIdx < MEADOW_MAX; t++) {
        const ang = (t / 36) * Math.PI * 2 + hash2(t, 71.3) * 0.4;
        const rad = t < 16 ? (0.25 + hash2(t, 81.1) * 0.42) : (0.66 + hash2(t, 91.7) * 0.90);
        const cx = Math.cos(ang) * rad, cz = Math.sin(ang) * rad;
        for (let b = 0; b < 8 && mIdx < MEADOW_MAX; b++) {
          const ba = (b / 8) * Math.PI * 2 + hash2(t * 13 + b, 12.2);
          const br = 0.015 + hash2(t * 19 + b, 14.5) * 0.085;
          const gx = cx + Math.cos(ba) * br, gz = cz + Math.sin(ba) * br;
          const info = grassSampleInfo(gx, gz, 9000 + t * 15 + b);
          if (!info) continue;

          const h = (0.145 + hash2(t * 11 + b, 4.4) * 0.105) * (0.6 + 0.4 * info.borderCov);
          const wScale = 0.95 + hash2(t * 7 + b, 6.6) * 0.25;
          gDummy.position.set(gx, 0.0, gz);
          gDummy.rotation.set(
            (hash2(t, b + 1) - 0.5) * 0.18,
            hash2(t * 5 + b, 9.8) * Math.PI * 2,
            (hash2(t, b + 9) - 0.5) * 0.18
          );
          gDummy.scale.set(wScale, h, wScale);
          gDummy.updateMatrix();
          meadowMesh.setMatrixAt(mIdx, gDummy.matrix);
          meadowMesh.setColorAt(mIdx, gCol);
          mIdx++;
        }
      }

      meadowMesh.count = mIdx;
      meadowMesh.instanceMatrix.needsUpdate = true;
      if (meadowMesh.instanceColor) meadowMesh.instanceColor.needsUpdate = true;
      scene.add(meadowMesh);

      function attachWindShader(mat, kind, isDepth) {
        if (!isDepth) mat.vertexColors = false;
        if (mat.userData._patched) return;
        mat.userData._patched = true;
        mat.customProgramCacheKey = () => (isDepth ? "living_depth_" : "living_tree_") + kind;

        mat.onBeforeCompile = (shader) => {
          shader.uniforms.uTime = windUniforms.uTime;
          shader.uniforms.uWindSpeed = windUniforms.uWindSpeed;
          shader.uniforms.uWindDir = windUniforms.uWindDir;
          shader.uniforms.uSunDir = windUniforms.uSunDir;
          shader.uniforms.uLeafTex = windUniforms.uLeafTex;
          shader.uniforms.uCursorPos = windUniforms.uCursorPos;
          shader.uniforms.uCursorVel = windUniforms.uCursorVel;
          shader.uniforms.uCursorStrength = windUniforms.uCursorStrength;

          let vDecl = `
            attribute vec4 color;
            uniform float uTime;
            uniform float uWindSpeed;
            uniform vec2 uWindDir;
            uniform vec3 uCursorPos;
            uniform vec2 uCursorVel;
            uniform float uCursorStrength;
          `;
          if (kind === "bark" && !isDepth) {
            vDecl += `
              varying float vBarkAo;
            `;
          } else if (kind === "canopy") {
            vDecl += `
              attribute vec2 uv1;
              attribute vec3 aPetiole;
              uniform sampler2D uLeafTex;
            `;
            if (!isDepth) {
              vDecl += `
                varying float vLifeAge;
                varying float vSunFacing;
              `;
            }
          }
          shader.vertexShader = vDecl + shader.vertexShader;

          const vertexBody = kind === "bark"
            ? `
            {
              ${!isDepth ? "vBarkAo = color.a;" : ""}
              float trunkW = color.r;
              float branchW = color.g;
              float brPhase = color.b * 6.2831853;
              float gustField = sin(dot(transformed.xz, uWindDir) * 0.45 - uTime * (1.2 + uWindSpeed * 1.45));
              float gust = mix(0.45, 1.50, gustField * 0.5 + 0.5) * uWindSpeed;
              vec2 perpDir = vec2(-uWindDir.y, uWindDir.x);

              vec2 trunkDisp = uWindDir * (trunkW * (0.014 * uWindSpeed + 0.010 * gust * (0.65 + 0.35 * sin(uTime * 1.1))))
                             + perpDir * (trunkW * 0.004 * uWindSpeed * cos(uTime * 0.85));
              vec2 branchDisp = uWindDir * (branchW * 0.068 * gust * sin(uTime * 2.15 + brPhase + transformed.x * 0.35))
                              + perpDir * (branchW * 0.024 * uWindSpeed * cos(uTime * 1.75 + brPhase));

              vec2 totalXZ = trunkDisp + branchDisp;
              transformed.xz += totalXZ;
              transformed.y -= 0.14 * dot(totalXZ, totalXZ);
            }
            `
            : `
            {
              vec4 lfState = texture2D(uLeafTex, uv1);
              ${!isDepth ? `
              vLifeAge = lfState.g;
              vSunFacing = clamp(dot(normalize(mat3(modelMatrix) * objectNormal), normalize(vec3(0.55, 0.72, 0.42))) * 0.5 + 0.5, 0.0, 1.0);
              ` : ""}
              if (lfState.a < 0.5 || lfState.r < 0.015) {
                transformed = vec3(0.0, -999.0, 0.0);
              } else {
                float lfScale = lfState.r;
                float droop = lfState.b * 0.042;
                float tipW = clamp(1.0 - uv.y, 0.0, 1.0);

                transformed = aPetiole + (transformed - aPetiole) * lfScale;
                transformed.y -= droop * tipW;

                float trunkW = color.r;
                float branchW = color.g;
                float brPhase = color.b * 6.2831853;
                float lfPhase = color.a * 6.2831853;

                float gustField = sin(dot(aPetiole.xz, uWindDir) * 0.45 - uTime * (1.2 + uWindSpeed * 1.45));
                float gust = mix(0.45, 1.50, gustField * 0.5 + 0.5) * uWindSpeed;
                vec2 perpDir = vec2(-uWindDir.y, uWindDir.x);

                vec2 trunkDisp = uWindDir * (trunkW * (0.014 * uWindSpeed + 0.010 * gust * (0.65 + 0.35 * sin(uTime * 1.1))))
                               + perpDir * (trunkW * 0.004 * uWindSpeed * cos(uTime * 0.85));
                vec2 branchDisp = uWindDir * (branchW * 0.068 * gust * sin(uTime * 2.15 + brPhase + aPetiole.x * 0.35))
                                + perpDir * (branchW * 0.024 * uWindSpeed * cos(uTime * 1.75 + brPhase));

                vec2 totalXZ = trunkDisp + branchDisp;
                float flutter = sin(uTime * (5.2 + 4.8 * uWindSpeed) + lfPhase + dot(aPetiole, vec3(3.1, 2.7, 3.7)));
                vec3 flutterDisp = vec3(uWindDir.x, 0.40, uWindDir.y) * (flutter * tipW * 0.025 * (0.15 + gust));

                // Localized cursor breeze rustles nearby canopy leaves
                float dCur = distance(aPetiole, uCursorPos);
                float curMask = exp(-(dCur * dCur) / 1.45) * uCursorStrength * tipW;
                vec2 curPush = uCursorVel * 0.16 * curMask;
                float curLift = 0.03 * curMask * sin(uTime * 14.0 + lfPhase);

                transformed.xz += totalXZ + curPush;
                transformed += flutterDisp;
                transformed.y += curLift - 0.14 * dot(totalXZ, totalXZ);
              }
            }
            `;

          shader.vertexShader = shader.vertexShader.replace(
            "#include <begin_vertex>",
            "#include <begin_vertex>\n" + vertexBody
          );

          if (!isDepth && kind === "bark") {
            shader.fragmentShader = "varying float vBarkAo;\n" + shader.fragmentShader;
            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <color_fragment>",
              `#include <color_fragment>
               // Lift shadowed bark grooves so wood texture stays clear under the canopy
               diffuseColor.rgb = diffuseColor.rgb * 1.45 + vec3(0.025, 0.017, 0.011);
               diffuseColor.rgb *= mix(0.84, 1.0, vBarkAo);`
            );
          } else if (!isDepth && kind === "canopy") {
            shader.fragmentShader = `
              varying float vLifeAge;
              varying float vSunFacing;
              vec3 leafStageColor(float s) {
                vec3 cBaby      = vec3(0.46, 0.82, 0.14);
                vec3 cGreen     = vec3(0.13, 0.48, 0.075);
                vec3 cDarkGreen = vec3(0.042, 0.20, 0.032);
                vec3 cYellow    = vec3(0.90, 0.62, 0.045);
                vec3 cOrange    = vec3(0.86, 0.21, 0.02);
                if (s < 0.22) return mix(cBaby, cGreen, smoothstep(0.0, 0.22, s));
                if (s < 0.48) return mix(cGreen, cDarkGreen, smoothstep(0.22, 0.48, s));
                if (s < 0.72) return mix(cDarkGreen, cYellow, smoothstep(0.48, 0.72, s));
                return mix(cYellow, cOrange, smoothstep(0.72, 0.96, s));
              }
            ` + shader.fragmentShader;

            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <color_fragment>",
              `#include <color_fragment>
               vec3 stageCol = leafStageColor(vLifeAge);
               diffuseColor.rgb *= stageCol;`
            );
            shader.fragmentShader = shader.fragmentShader.replace(
              "#include <emissivemap_fragment>",
              `#include <emissivemap_fragment>
               // Gentle subsurface leaf translucency keeps underside foliage fresh
               totalEmissiveRadiance += diffuseColor.rgb * (0.14 + 0.10 * vSunFacing);`
            );
          }
        };
      }

      // Dynamic falling + wind-swept ground leaf InstancedMesh
      const leafPos = new Float32Array([
        0.0, 0.0, 0.0,
        -0.155, 0.28, 0.016, 0.0, 0.28, 0.036, 0.155, 0.28, 0.016,
        -0.220, 0.55, 0.022, 0.0, 0.55, 0.048, 0.220, 0.55, 0.022,
        -0.145, 0.81, 0.012, 0.0, 0.81, 0.030, 0.145, 0.81, 0.012,
        0.0, 1.00, -0.016,
      ]);
      // Match Blender -> glTF UV convention (petiole v_gltf=1.0 -> tip v_gltf=0.0)
      const leafUvs = new Float32Array([
        0.5, 1.0,
        0.148, 0.72, 0.5, 0.72, 0.852, 0.72,
        0.0, 0.45, 0.5, 0.45, 1.0, 0.45,
        0.170, 0.19, 0.5, 0.19, 0.830, 0.19,
        0.5, 0.0,
      ]);
      const leafIdx = [
        0, 2, 1, 0, 3, 2, 1, 2, 5, 1, 5, 4,
        2, 3, 6, 2, 6, 5, 4, 5, 8, 4, 8, 7,
        5, 6, 9, 5, 9, 8, 7, 8, 10, 8, 9, 10,
      ];
      const fallingGeo = new THREE.BufferGeometry();
      fallingGeo.setAttribute("position", new THREE.BufferAttribute(leafPos, 3));
      fallingGeo.setAttribute("uv", new THREE.BufferAttribute(leafUvs, 2));
      fallingGeo.setIndex(leafIdx);
      fallingGeo.computeVertexNormals();

      const fallingMat = new THREE.MeshStandardMaterial({
        side: THREE.DoubleSide,
        roughness: 0.52,
        metalness: 0.0,
        alphaTest: 0.42,
      });
      const fallingMesh = new THREE.InstancedMesh(fallingGeo, fallingMat, MAX_FALLING);
      fallingMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      fallingMesh.castShadow = true;
      fallingMesh.receiveShadow = true;
      fallingMesh.frustumCulled = false;
      scene.add(fallingMesh);

      const leafPool = [];
      const dummyObj = new THREE.Object3D();
      const tmpColor = new THREE.Color();
      for (let i = 0; i < MAX_FALLING; i++) {
        leafPool.push({
          active: false,
          grounded: false,
          pos: new THREE.Vector3(),
          vel: new THREE.Vector3(),
          rot: new THREE.Euler(),
          angVel: new THREE.Vector3(),
          scale: 0.16,
          phase: Math.random() * 6.283,
          grip: 0.5 + Math.random() * 0.6,
        });
        dummyObj.scale.setScalar(0);
        dummyObj.updateMatrix();
        fallingMesh.setMatrixAt(i, dummyObj.matrix);
        fallingMesh.setColorAt(i, tmpColor.setHex(0xffffff));
      }

      function lifeColorSRGB(stage, targetColor) {
        const stops = [
          [0.00, 0xb2e452],
          [0.22, 0x4db540],
          [0.46, 0x205e1a],
          [0.72, 0xf2c842],
          [1.00, 0xe85e1e],
        ];
        for (let i = 0; i < stops.length - 1; i++) {
          const [t0, h0] = stops[i];
          const [t1, h1] = stops[i + 1];
          if (stage <= t1) {
            const u = (stage - t0) / (t1 - t0);
            targetColor.setHex(h0).lerp(new THREE.Color(h1), THREE.MathUtils.clamp(u, 0, 1));
            return targetColor;
          }
        }
        return targetColor.setHex(0xe0581c);
      }

      function seedInitialGroundLeaves() {
        for (let i = 0; i < 18; i++) {
          const ang = Math.random() * Math.PI * 2;
          const r = 0.55 + Math.random() * 2.55;
          const slot = leafPool[i];
          slot.active = true;
          slot.grounded = true;
          slot.pos.set(Math.cos(ang) * r, 0.009, Math.sin(ang) * r);
          slot.vel.set(0, 0, 0);
          slot.rot.set(Math.PI * 0.5 + (Math.random() - 0.5) * 0.16, (Math.random() - 0.5) * 0.16, Math.random() * 6.28);
          slot.scale = 0.13 + Math.random() * 0.05;
          lifeColorSRGB(0.68 + Math.random() * 0.32, tmpColor);
          fallingMesh.setColorAt(i, tmpColor);
        }
        if (fallingMesh.instanceColor) fallingMesh.instanceColor.needsUpdate = true;
      }
      seedInitialGroundLeaves();

      // Lifecycle state array for every canopy leaf site
      const leaves = [];

      function initCanopyLifecycle(root) {
        leaves.length = 0;
        root.traverse((obj) => {
          if (!obj.isMesh || !obj.name.includes("Canopy")) return;
          const geom = obj.geometry;
          const posAttr = geom.attributes.position;
          const uvAttr = geom.attributes.uv;
          const uv1Attr = geom.attributes.uv1;
          const colAttr = geom.attributes.color;
          if (!posAttr || !uvAttr || !uv1Attr) return;

          // Copy real veined + alpha-cutout textures to the falling-leaf InstancedMesh
          if (obj.material) {
            fallingMat.map = obj.material.map;
            fallingMat.normalMap = obj.material.normalMap;
            fallingMat.roughnessMap = obj.material.roughnessMap;
            fallingMat.alphaTest = 0.42;
            fallingMat.needsUpdate = true;
          }

          // Locate exact petiole vertex (highest uv.y == 1.0 in glTF) per texIdx even after Draco
          const groups = new Map();
          for (let i = 0; i < posAttr.count; i++) {
            const tx = Math.min(TEX_SIZE - 1, Math.max(0, Math.floor(uv1Attr.getX(i) * TEX_SIZE)));
            const ty = Math.min(TEX_SIZE - 1, Math.max(0, Math.floor(uv1Attr.getY(i) * TEX_SIZE)));
            const texIdx = ty * TEX_SIZE + tx;
            const vY = uvAttr.getY(i);
            let g = groups.get(texIdx);
            if (!g) {
              g = {
                texIdx,
                verts: [i],
                petioleIdx: i,
                bestUvY: vY,
                trunkW: colAttr ? colAttr.getX(i) : 0.6,
                branchW: colAttr ? colAttr.getY(i) : 0.6,
                brPhase: colAttr ? colAttr.getZ(i) : 0.5,
              };
              groups.set(texIdx, g);
            } else {
              g.verts.push(i);
              if (vY > g.bestUvY) {
                g.bestUvY = vY;
                g.petioleIdx = i;
              }
            }
          }

          const petioleArray = new Float32Array(posAttr.count * 3);
          for (const g of groups.values()) {
            const px = posAttr.getX(g.petioleIdx);
            const py = posAttr.getY(g.petioleIdx);
            const pz = posAttr.getZ(g.petioleIdx);
            for (const vi of g.verts) {
              petioleArray[vi * 3] = px;
              petioleArray[vi * 3 + 1] = py;
              petioleArray[vi * 3 + 2] = pz;
            }

            // Cluster leaf colors naturally by 3D crown/branch zone while keeping greens dominant everywhere
            const zoneNoise = fbm2(px * 0.95 + py * 0.35 + 1.7, pz * 0.95 - py * 0.25 + 4.3);
            const sunHeight = THREE.MathUtils.clamp((py - 2.05) / 2.55, 0.0, 1.0);
            const warmZone = THREE.MathUtils.clamp(zoneNoise * 0.72 + sunHeight * 0.14 + (g.brPhase - 0.5) * 0.22, 0.0, 1.0);
            // Warm (yellow/orange) share varies smoothly from ~13% in lush green zones to <=44% max in warm pockets
            const warmFrac = 0.13 + 0.31 * Math.pow(warmZone, 1.15);

            const r = Math.random();
            const isDormant = r < 0.06;
            let age = 0.36;
            if (!isDormant) {
              const u = (r - 0.06) / 0.94;
              if (u < warmFrac) {
                const wu = u / Math.max(warmFrac, 0.01);
                age = wu < 0.58 ? (0.52 + (wu / 0.58) * 0.20) : (0.72 + ((wu - 0.58) / 0.42) * 0.23);
              } else {
                const gu = (u - warmFrac) / (1.0 - warmFrac);
                const flushZone = fbm2(px * 1.15 - 3.4, pz * 1.15 + 2.1);
                const isInner = Math.hypot(px, pz) < 1.25 || py < 2.85;
                // Deeper/inner areas lean toward dark green & green; outer flush patches show more light green
                const lightCut = THREE.MathUtils.clamp(0.14 + 0.28 * flushZone + (isInner ? -0.06 : 0.08), 0.10, 0.42);
                const darkStart = lightCut + 0.34;
                if (gu < lightCut) {
                  age = (gu / lightCut) * 0.18;
                } else if (gu < darkStart) {
                  age = 0.18 + ((gu - lightCut) / (darkStart - lightCut)) * 0.12;
                } else {
                  age = 0.30 + ((gu - darkStart) / (1.0 - darkStart)) * 0.18;
                }
              }
            }
            const leafScale = isDormant ? 0.0 : (age < 0.22 ? 0.22 + (age / 0.22) * 0.78 : 1.0);
            leaves.push({
              texIdx: g.texIdx,
              px, py, pz,
              trunkW: g.trunkW,
              branchW: g.branchW,
              brPhase: g.brPhase,
              attached: !isDormant,
              dormantTimer: isDormant ? 3.0 + Math.random() * 10.0 : 0.0,
              age,
              rate: 0.00028 + Math.random() * 0.00038,
              grip: 0.65 + Math.random() * 0.90,
              scale: leafScale,
            });
          }
          geom.setAttribute("aPetiole", new THREE.BufferAttribute(petioleArray, 3));
        });
        syncLeafTexture();
      }

      function syncLeafTexture() {
        for (let i = 0; i < leaves.length; i++) {
          const lf = leaves[i];
          const o = lf.texIdx * 4;
          leafTexData[o] = Math.round(THREE.MathUtils.clamp(lf.scale, 0, 1) * 255);
          leafTexData[o + 1] = Math.round(THREE.MathUtils.clamp(lf.age, 0, 1) * 255);
          const droop = lf.age > 0.72 ? (lf.age - 0.72) / 0.28 : 0.0;
          leafTexData[o + 2] = Math.round(THREE.MathUtils.clamp(droop, 0, 1) * 255);
          leafTexData[o + 3] = lf.attached ? 255 : 0;
        }
        leafTex.needsUpdate = true;
      }

      function spawnFallingFromLeaf(lf, windSpeed, windDir) {
        let slotIdx = -1;
        for (let i = 0; i < MAX_FALLING; i++) {
          if (!leafPool[i].active) {
            slotIdx = i;
            break;
          }
        }
        if (slotIdx < 0) {
          // Reuse any grounded leaf first so active air drops keep falling smoothly
          for (let i = 0; i < MAX_FALLING; i++) {
            if (leafPool[i].grounded) {
              slotIdx = i;
              break;
            }
          }
          if (slotIdx < 0) slotIdx = Math.floor(Math.random() * MAX_FALLING);
        }

        const t = windUniforms.uTime.value;
        const gustField = Math.sin((lf.px * windDir.x + lf.pz * windDir.y) * 0.45 - t * (1.2 + windSpeed * 1.45));
        const gust = THREE.MathUtils.lerp(0.45, 1.50, gustField * 0.5 + 0.5) * windSpeed;
        const dx = windDir.x * (lf.trunkW * 0.09 * windSpeed + lf.branchW * 0.092 * gust);
        const dz = windDir.y * (lf.trunkW * 0.09 * windSpeed + lf.branchW * 0.092 * gust);

        const slot = leafPool[slotIdx];
        slot.active = true;
        slot.grounded = false;
        slot.pos.set(lf.px + dx, Math.max(0.2, lf.py), lf.pz + dz);
        slot.vel.set(
          windDir.x * windSpeed * (0.75 + Math.random() * 0.6),
          -0.20 - Math.random() * 0.25,
          windDir.y * windSpeed * (0.75 + Math.random() * 0.6)
        );
        slot.rot.set(Math.random() * 6.28, Math.random() * 6.28, Math.random() * 6.28);
        slot.angVel.set((Math.random() - 0.5) * 4.5, (Math.random() - 0.5) * 4.5, (Math.random() - 0.5) * 4.5);
        slot.scale = 0.145 + Math.random() * 0.035;
        lifeColorSRGB(lf.age, tmpColor);
        fallingMesh.setColorAt(slotIdx, tmpColor);
        if (fallingMesh.instanceColor) fallingMesh.instanceColor.needsUpdate = true;
      }

      // Procedural Web Audio API Wind + Rustling Leaves
      const soundBtn = document.getElementById("sound-btn");
      let audioCtx = null;
      let windGain = null;
      let windFilter = null;
      let rustleGain = null;
      let rustleFilter = null;
      let soundOn = false;

      function ensureAudio() {
        if (audioCtx) return;
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        audioCtx = new AC();

        const length = audioCtx.sampleRate * 4;
        const buf = audioCtx.createBuffer(2, length, audioCtx.sampleRate);
        for (let ch = 0; ch < 2; ch++) {
          const data = buf.getChannelData(ch);
          let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
          for (let i = 0; i < length; i++) {
            const white = Math.random() * 2 - 1;
            b0 = 0.99886 * b0 + white * 0.0555179;
            b1 = 0.99332 * b1 + white * 0.0750759;
            b2 = 0.96900 * b2 + white * 0.1538520;
            b3 = 0.86650 * b3 + white * 0.3104856;
            b4 = 0.55000 * b4 + white * 0.5329522;
            b5 = -0.7616 * b5 - white * 0.0168980;
            data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.08;
            b6 = white * 0.115926;
          }
          // Smooth crossfade loop seam over 0.1 s
          const fade = Math.floor(audioCtx.sampleRate * 0.1);
          for (let i = 0; i < fade; i++) {
            const w = i / fade;
            data[i] = data[i] * w + data[length - fade + i] * (1 - w);
          }
        }

        const srcWind = audioCtx.createBufferSource();
        srcWind.buffer = buf;
        srcWind.loop = true;
        windFilter = audioCtx.createBiquadFilter();
        windFilter.type = "bandpass";
        windFilter.frequency.value = 260;
        windFilter.Q.value = 1.1;
        windGain = audioCtx.createGain();
        windGain.gain.value = 0.0;
        srcWind.connect(windFilter);
        windFilter.connect(windGain);
        windGain.connect(audioCtx.destination);
        srcWind.start();

        const srcLeaf = audioCtx.createBufferSource();
        srcLeaf.buffer = buf;
        srcLeaf.loop = true;
        srcLeaf.playbackRate.value = 1.18;
        rustleFilter = audioCtx.createBiquadFilter();
        rustleFilter.type = "highpass";
        rustleFilter.frequency.value = 2600;
        rustleFilter.Q.value = 0.9;
        rustleGain = audioCtx.createGain();
        rustleGain.gain.value = 0.0;
        srcLeaf.connect(rustleFilter);
        rustleFilter.connect(rustleGain);
        rustleGain.connect(audioCtx.destination);
        srcLeaf.start();
      }

      function toggleSound() {
        soundOn = !soundOn;
        if (soundOn) {
          ensureAudio();
          if (audioCtx && audioCtx.state === "suspended") audioCtx.resume();
        }
        soundBtn.classList.toggle("active", soundOn);
        soundBtn.setAttribute("aria-pressed", soundOn ? "true" : "false");
        soundBtn.textContent = soundOn ? "Sound \u2014 On" : "Sound \u2014 Off";
      }
      soundBtn.addEventListener("click", toggleSound);

      // Sparse procedural distant bird chirps / trills in Web Audio
      let nextBirdTime = 2.0;
      function playDistantBirdChirp() {
        if (!audioCtx || !soundOn || audioCtx.state !== "running") return;
        const now = audioCtx.currentTime;
        const syllables = 2 + Math.floor(Math.random() * 2);
        const baseFreq = 2500 + Math.random() * 1400;
        const pan = audioCtx.createStereoPanner ? audioCtx.createStereoPanner() : null;
        if (pan) {
          pan.pan.value = (Math.random() - 0.5) * 1.4;
          pan.connect(audioCtx.destination);
        }
        const dest = pan || audioCtx.destination;
        for (let s = 0; s < syllables; s++) {
          const t0 = now + s * (0.11 + Math.random() * 0.05);
          const dur = 0.075 + Math.random() * 0.045;
          const osc = audioCtx.createOscillator();
          const gain = audioCtx.createGain();
          osc.type = "sine";
          osc.frequency.setValueAtTime(baseFreq * (1.0 + s * 0.08), t0);
          osc.frequency.exponentialRampToValueAtTime(baseFreq * (1.28 + Math.random() * 0.22), t0 + dur * 0.65);
          osc.frequency.exponentialRampToValueAtTime(baseFreq * 0.92, t0 + dur);
          gain.gain.setValueAtTime(0.0001, t0);
          gain.gain.exponentialRampToValueAtTime(0.022 + Math.random() * 0.014, t0 + 0.014);
          gain.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
          osc.connect(gain);
          gain.connect(dest);
          osc.start(t0);
          osc.stop(t0 + dur + 0.02);
        }
      }

      // Pointer raycast for subtle interactive cursor breeze across canopy, grass & ground leaves
      const raycaster = new THREE.Raycaster();
      const pointerNdc = new THREE.Vector2();
      const groundPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
      const canopyPlane = new THREE.Plane(new THREE.Vector3(0, 0, 1), -0.2);
      const hitGround = new THREE.Vector3();
      const hitCanopy = new THREE.Vector3();
      const prevCursorWorld = new THREE.Vector3();
      let cursorHasPrev = false;

      canvas.addEventListener("pointermove", (e) => {
        pointerNdc.x = (e.clientX / window.innerWidth) * 2 - 1;
        pointerNdc.y = -(e.clientY / window.innerHeight) * 2 + 1;
        raycaster.setFromCamera(pointerNdc, camera);
        const targetPt = new THREE.Vector3();
        if (raycaster.ray.intersectPlane(canopyPlane, hitCanopy) && hitCanopy.y > 1.3 && Math.hypot(hitCanopy.x, hitCanopy.z) < 3.2) {
          targetPt.copy(hitCanopy);
        } else if (raycaster.ray.intersectPlane(groundPlane, hitGround)) {
          targetPt.copy(hitGround);
        } else {
          return;
        }
        if (cursorHasPrev) {
          const vx = THREE.MathUtils.clamp((targetPt.x - prevCursorWorld.x) * 8.0, -2.5, 2.5);
          const vz = THREE.MathUtils.clamp((targetPt.z - prevCursorWorld.z) * 8.0, -2.5, 2.5);
          windUniforms.uCursorVel.value.lerp(new THREE.Vector2(vx, vz), 0.55);
          windUniforms.uCursorStrength.value = Math.min(1.0, windUniforms.uCursorStrength.value + 0.45);
        }
        windUniforms.uCursorPos.value.copy(targetPt);
        prevCursorWorld.copy(targetPt);
        cursorHasPrev = true;
      });

      // Theme toggle
      const themeBtn = document.getElementById("theme-toggle");
      function applyTheme(mode) {
        const isLight = mode === "light";
        document.documentElement.dataset.theme = mode;
        themeBtn.textContent = isLight ? "Dark" : "Light";
        themeBtn.setAttribute("aria-pressed", isLight ? "true" : "false");
        groundMat.opacity = isLight ? 0.22 : 0.34;
        renderer.toneMappingExposure = isLight ? 1.15 : 1.04;
      }
      themeBtn.addEventListener("click", () => {
        const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
        applyTheme(next);
        try { localStorage.setItem("ritu-theme", next); } catch (_) {}
      });
      try {
        applyTheme(localStorage.getItem("ritu-theme") === "light" ? "light" : "dark");
      } catch (_) {
        applyTheme("dark");
      }

      // Load GLB
      const dracoLoader = new DRACOLoader();
      dracoLoader.setDecoderPath("https://www.gstatic.com/draco/versioned/decoders/1.5.7/");
      const gltfLoader = new GLTFLoader();
      gltfLoader.setDRACOLoader(dracoLoader);

      gltfLoader.load(MODEL_URI, (gltf) => {
        const root = gltf.scene;
        root.traverse((obj) => {
          if (!obj.isMesh) return;
          const kind = obj.name.includes("Canopy") ? "canopy" : "bark";
          obj.castShadow = true;
          obj.receiveShadow = true;
          if (kind === "canopy" && obj.material) {
            obj.material.alphaTest = 0.42;
            obj.material.side = THREE.DoubleSide;
            obj.material.transparent = false;
          }
          attachWindShader(obj.material, kind, false);
          const depthMat = new THREE.MeshDepthMaterial({
            depthPacking: THREE.RGBADepthPacking,
            map: kind === "canopy" && obj.material ? obj.material.map : null,
            alphaTest: kind === "canopy" ? 0.42 : 0.0,
            side: THREE.DoubleSide,
          });
          attachWindShader(depthMat, kind, true);
          obj.customDepthMaterial = depthMat;
        });
        scene.add(root);
        initCanopyLifecycle(root);
      });

      window.addEventListener("resize", () => {
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
      });

      window.__WIND_TREE__ = {
        getStats: () => {
          let attached = 0, baby = 0, green = 0, orange = 0, groundCount = 0, airCount = 0;
          for (const lf of leaves) {
            if (!lf.attached) continue;
            attached++;
            if (lf.age < 0.20) baby++;
            else if (lf.age < 0.70) green++;
            else orange++;
          }
          for (const p of leafPool) {
            if (!p.active) continue;
            if (p.grounded) groundCount++;
            else airCount++;
          }
          return {
            totalSites: leaves.length,
            attached, baby, green, orange,
            groundCount, airCount,
            updraftAirLeaves: leafPool.filter(p => p.active && !p.grounded && p.vel.y > 0).length,
            windSpeed: Number(windUniforms.uWindSpeed.value.toFixed(3)),
            soundOn,
          };
        },
        triggerGust: () => { gustBoost = 0.45; },
      };

      let lastTime = performance.now();
      let gustBoost = 0.0;

      function animate(now) {
        requestAnimationFrame(animate);
        const dt = Math.min(0.05, (now - lastTime) / 1000);
        lastTime = now;

        const t = windUniforms.uTime.value + dt;
        windUniforms.uTime.value = t;

        // Autonomous organic breeze: calm spells -> gentle sway -> soft breeze swells
        gustBoost = Math.max(0.0, gustBoost - dt * 0.10);
        const waveA = Math.sin(t * 0.21) * 0.5 + 0.5;
        const waveB = Math.sin(t * 0.53 + 1.4) * 0.5 + 0.5;
        const gustPulse = Math.pow(Math.max(0, Math.sin(t * 0.16 - 0.8)), 4.0);
        const windSpeed = Math.max(0.16, 0.18 + 0.34 * waveA * waveB + 0.38 * Math.max(gustPulse, gustBoost));
        const windAngle = 0.55 + 0.55 * Math.sin(t * 0.08) + 0.20 * Math.cos(t * 0.19);

        windUniforms.uWindSpeed.value = windSpeed;
        windUniforms.uWindDir.value.set(Math.cos(windAngle), Math.sin(windAngle));
        const wd = windUniforms.uWindDir.value;

        // Count falling leaves currently in the air so only 3-5 drift at once
        let airFallingNow = 0;
        for (let i = 0; i < MAX_FALLING; i++) {
          if (leafPool[i].active && !leafPool[i].grounded) airFallingNow++;
        }
        const maxAirTarget = windSpeed > 0.46 ? 5 : 3;

        // Update audio synthesis synchronized with wind gusts & canopy leaf count
        let attachedCount = 0;
        if (leaves.length > 0) {
          for (let i = 0; i < leaves.length; i++) {
            const lf = leaves[i];
            if (lf.attached) {
              attachedCount++;
              lf.age = Math.min(0.995, lf.age + lf.rate * dt);
              if (lf.age < 0.22) {
                lf.scale = 0.14 + (lf.age / 0.22) * 0.86;
              } else {
                lf.scale = 1.0;
              }
              if (lf.age >= 0.82 && airFallingNow < maxAirTarget) {
                const over = (lf.age - 0.82) / 0.18;
                const detachChance = (over * over * (0.04 + Math.pow(windSpeed, 2.0) * 0.22) / lf.grip) * dt;
                if (Math.random() < detachChance) {
                  lf.attached = false;
                  lf.scale = 0.0;
                  lf.dormantTimer = 10.0 + Math.random() * 14.0;
                  spawnFallingFromLeaf(lf, windSpeed, wd);
                  airFallingNow++;
                }
              }
            } else {
              lf.dormantTimer -= dt;
              if (lf.dormantTimer <= 0.0) {
                lf.attached = true;
                lf.age = 0.0;
                lf.scale = 0.14;
              }
            }
          }
          syncLeafTexture();
        }

        if (audioCtx && windGain && rustleGain) {
          const ct = audioCtx.currentTime;
          const normW = THREE.MathUtils.clamp((windSpeed - 0.18) / 1.5, 0, 1);
          const canopyRatio = leaves.length > 0 ? attachedCount / leaves.length : 1.0;
          if (soundOn) {
            windFilter.frequency.setTargetAtTime(170 + normW * 540, ct, 0.12);
            windGain.gain.setTargetAtTime(0.02 + normW * 0.20, ct, 0.12);
            rustleFilter.frequency.setTargetAtTime(3400 - normW * 1200, ct, 0.10);
            rustleGain.gain.setTargetAtTime((0.005 + Math.pow(normW, 1.5) * 0.18) * canopyRatio, ct, 0.08);
            if (t >= nextBirdTime) {
              playDistantBirdChirp();
              nextBirdTime = t + 4.5 + Math.random() * 7.5;
            }
          } else {
            windGain.gain.setTargetAtTime(0.0, ct, 0.08);
            rustleGain.gain.setTargetAtTime(0.0, ct, 0.08);
          }
        }

        // Decay cursor breeze smoothly
        windUniforms.uCursorStrength.value *= Math.max(0, 1.0 - dt * 2.4);
        windUniforms.uCursorVel.value.multiplyScalar(Math.max(0, 1.0 - dt * 4.5));
        const cPos = windUniforms.uCursorPos.value;
        const cVel = windUniforms.uCursorVel.value;
        const cStr = windUniforms.uCursorStrength.value;

        // Falling glide/updraft physics + circular wind-eddy ground sweep + cursor breeze
        let poolDirty = false;
        const groundThreshold = 0.34;
        const perpX = -wd.y;
        const perpZ = wd.x;
        for (let i = 0; i < MAX_FALLING; i++) {
          const p = leafPool[i];
          if (!p.active) continue;
          poolDirty = true;

          if (!p.grounded) {
            // Aerodynamic leaf glide: sweeps laterally, catches upward wind lift pockets, then drops
            const glide = Math.sin(t * 2.15 + p.phase);
            const liftWave = Math.sin(t * 3.1 + p.phase * 1.7);
            const updraft = Math.max(0.0, liftWave) * (0.34 + windSpeed * 1.25);

            const targetVx = wd.x * (windSpeed * 1.15 + 0.08) + perpX * glide * (0.48 + windSpeed * 0.72);
            const targetVz = wd.y * (windSpeed * 1.15 + 0.08) + perpZ * glide * (0.48 + windSpeed * 0.72);
            p.vel.x += (targetVx - p.vel.x) * dt * 2.4;
            p.vel.z += (targetVz - p.vel.z) * dt * 2.4;
            p.vel.y += (-0.54 + updraft - p.vel.y * 1.65) * dt;
            p.vel.y = THREE.MathUtils.clamp(p.vel.y, -0.82, 0.42);

            p.pos.addScaledVector(p.vel, dt);
            p.rot.x += (p.angVel.x * 0.65 + glide * 1.4) * dt;
            p.rot.y += p.angVel.y * 0.75 * dt;
            p.rot.z += (p.angVel.z * 0.65 + liftWave * 1.2) * dt;

            if (p.pos.y <= 0.009) {
              p.pos.y = 0.009;
              p.grounded = true;
              p.vel.set(0, 0, 0);
              p.rot.x = Math.PI * 0.5 + (Math.random() - 0.5) * 0.16;
              p.rot.y = (Math.random() - 0.5) * 0.16;
              p.rot.z = Math.random() * 6.28;
            }
          } else {
            // Swirling circular eddy around the trunk + cursor swipe scatter
            const localGust = windSpeed * (0.82 + 0.32 * Math.sin(t * 2.0 + p.pos.x * 0.75 + p.phase));
            const curDist = Math.hypot(p.pos.x - cPos.x, p.pos.z - cPos.z);
            const curHit = cStr > 0.05 && cPos.y < 1.3 && curDist < 1.45;
            if (localGust > groundThreshold * p.grip || curHit) {
              const push = Math.max(0.0, (localGust - groundThreshold * p.grip) * 1.85);
              const rHoriz = Math.max(0.35, Math.hypot(p.pos.x, p.pos.z));
              const tangX = -p.pos.z / rHoriz;
              const tangZ = p.pos.x / rHoriz;
              const radX = p.pos.x / rHoriz;
              const radZ = p.pos.z / rHoriz;
              let targetGx = (tangX * 0.85 + wd.x * 0.42 + radX * 0.18) * push;
              let targetGz = (tangZ * 0.85 + wd.y * 0.42 + radZ * 0.18) * push;
              if (curHit) {
                const cFalloff = (1.0 - curDist / 1.45) * cStr;
                targetGx += (cVel.x * 1.4 + ((p.pos.x - cPos.x) / Math.max(0.15, curDist)) * 0.9) * cFalloff;
                targetGz += (cVel.y * 1.4 + ((p.pos.z - cPos.z) / Math.max(0.15, curDist)) * 0.9) * cFalloff;
              }
              p.vel.x += (targetGx - p.vel.x) * Math.min(1, dt * 3.0);
              p.vel.z += (targetGz - p.vel.z) * Math.min(1, dt * 3.0);
              p.pos.x += p.vel.x * dt;
              p.pos.z += p.vel.z * dt;
              const hop = Math.max(push, curHit ? cStr * 1.2 : 0);
              p.pos.y = 0.009 + Math.max(0, Math.sin(t * 8.0 + p.phase)) * Math.min(0.14, hop * 0.08);
              p.rot.z += (push + (curHit ? 1.5 : 0)) * 1.9 * dt;
              p.rot.x = Math.PI * 0.5 + Math.sin(t * 6.5 + p.phase) * 0.32;
            } else {
              p.pos.y += (0.009 - p.pos.y) * Math.min(1, dt * 8.0);
              p.rot.x += (Math.PI * 0.5 - p.rot.x) * Math.min(1, dt * 6.0);
              p.vel.multiplyScalar(Math.max(0, 1 - dt * 5.0));
            }
            if (Math.hypot(p.pos.x, p.pos.z) > 5.4) {
              p.active = false;
              p.grounded = false;
              dummyObj.scale.setScalar(0);
              dummyObj.updateMatrix();
              fallingMesh.setMatrixAt(i, dummyObj.matrix);
              continue;
            }
          }

          const distFade = THREE.MathUtils.clamp((5.4 - Math.hypot(p.pos.x, p.pos.z)) / 1.0, 0, 1);
          dummyObj.position.copy(p.pos);
          dummyObj.rotation.copy(p.rot);
          dummyObj.scale.setScalar(p.scale * distFade);
          dummyObj.updateMatrix();
          fallingMesh.setMatrixAt(i, dummyObj.matrix);
        }
        if (poolDirty) fallingMesh.instanceMatrix.needsUpdate = true;

        controls.update();
        renderer.render(scene, camera);
      }

      requestAnimationFrame(animate);
    </script>
  </body>
</html>
"""


def main():
    html = TEMPLATE.replace("__MODEL_URI__", data_uri("tree.glb"))
    assert "__MODEL_URI__" not in html
    out = HERE / "index.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size / 1024 / 1024:.2f} MiB)")


if __name__ == "__main__":
    main()
