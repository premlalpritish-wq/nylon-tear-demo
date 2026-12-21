"""
Builds the studio-grade interactive WebGL sheer nylon demo (nylon_tear_interactive.html)
powered by:
- Real Three.js r170 PBR (MeshPhysicalMaterial + onBeforeCompile)
- Procedural HDR Studio Softbox Environment Map (PMREMGenerator)
- Real PCFSoftShadowMap self-shadows (skirt -> thighs, crossed leg -> back leg, feet -> floor)
- Rigged 7-bone Blender GLB with PelvisCap (23,400 tris) & Grounded 2-Bone Analytic IK
- 10-keyframe Catmull-Rom spline choreography + reactive flinch + spring-damped skirt flutter
- Dual 1024x1024 persistent damage/detail canvases + 3D vertex-displaced curled tear rims
- Organic domain-warped clearcoat liquid rivulets & droplets (ZERO opaque white stripes!)
"""
import base64
from pathlib import Path

ROOT = Path(__file__).parent
GLB_PATH = ROOT / "nylon_legs.glb"
HTML_PATH = ROOT / "nylon_tear_interactive.html"
INDEX_PATH = ROOT / "index.html"

glb_b64 = base64.b64encode(GLB_PATH.read_bytes()).decode("ascii")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Interactive Sheer Nylon — Studio PBR, Softbox IBL &amp; Living Rig</title>
<style>
  :root {{
    --panel: rgba(34, 35, 41, 0.72);
    --border: rgba(255, 255, 255, 0.15);
    --text: #f5f6f9;
    --muted: #c2c6d2;
    --accent: #ef8a8e;
    --wet: #74c0f4;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%; height: 100%; overflow: hidden;
    background: radial-gradient(circle at 50% 42%, #50515a 0%, #3d3e46 58%, #2e2f36 100%);
    color: var(--text);
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    user-select: none;
  }}
  #app {{ position: relative; width: 100%; height: 100%; }}
  canvas#gl {{ display: block; width: 100%; height: 100%; cursor: grab; }}
  canvas#gl.pulling {{ cursor: grabbing; }}
  canvas#gl.slash-mode {{ cursor: crosshair; }}
  canvas#gl.wet-mode {{ cursor: cell; }}

  .hud-title {{
    position: absolute; top: 14px; left: 14px;
    padding: 10px 14px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 10px;
    backdrop-filter: blur(12px);
    max-width: 248px;
    pointer-events: none;
  }}
  .hud-title h1 {{ font-size: 13px; font-weight: 600; letter-spacing: 0.015em; margin-bottom: 2px; }}
  .hud-title p {{ font-size: 11px; color: var(--muted); line-height: 1.38; }}
  .badge {{
    display: inline-block; margin-top: 5px;
    font-size: 9.5px; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;
    padding: 2px 6px; border-radius: 99px;
    background: rgba(255,255,255,0.10); color: #eceef4;
    border: 1px solid rgba(255,255,255,0.12);
  }}

  .panel {{
    position: absolute; top: 14px; right: 14px;
    width: 230px;
    padding: 11px 13px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    backdrop-filter: blur(14px);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.30);
    display: flex; flex-direction: column; gap: 8px;
  }}
  .sec {{
    font-size: 9.5px; font-weight: 600; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--muted); margin-bottom: 4px;
  }}
  .btn-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5px; }}
  .btn-row3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 4px; }}
  button {{
    appearance: none;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.13);
    color: var(--text);
    padding: 5.5px 6px;
    border-radius: 7px;
    font-size: 10.6px; font-weight: 500;
    cursor: pointer;
    transition: background 0.14s, border-color 0.14s, transform 0.08s;
  }}
  button:hover {{ background: rgba(255, 255, 255, 0.16); }}
  button:active {{ transform: scale(0.97); }}
  button.active {{
    background: rgba(239, 138, 142, 0.30);
    border-color: rgba(239, 138, 142, 0.85);
    color: #fff;
  }}
  button.wet-active {{
    background: rgba(116, 192, 244, 0.28);
    border-color: rgba(116, 192, 244, 0.85);
    color: #fff;
  }}
  button.sub-active {{
    background: rgba(255, 255, 255, 0.24);
    border-color: rgba(255, 255, 255, 0.50);
    color: #fff;
  }}
  button.primary {{
    background: linear-gradient(135deg, #ee8289, #cb5a69);
    border-color: rgba(255, 255, 255, 0.22);
    color: #fff; font-weight: 600;
  }}
  button.primary:hover {{ filter: brightness(1.08); }}

  .divider {{ height: 1px; background: var(--border); }}
  .slider-row {{ display: flex; flex-direction: column; gap: 2px; }}
  .slider-head {{ display: flex; justify-content: space-between; font-size: 10.6px; }}
  .slider-head span:last-child {{ color: var(--muted); font-variant-numeric: tabular-nums; }}
  input[type="range"] {{
    width: 100%; accent-color: var(--accent); cursor: pointer; height: 4px;
  }}

  .status {{
    position: absolute; bottom: 14px; left: 50%; transform: translateX(-50%);
    padding: 6px 13px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 99px;
    backdrop-filter: blur(10px);
    font-size: 11px; color: var(--muted);
    display: flex; align-items: center; gap: 8px;
    white-space: nowrap;
  }}
  .dot {{
    width: 7px; height: 7px; border-radius: 50%; background: #5eead4;
    box-shadow: 0 0 8px #5eead4;
  }}
  .hint {{ color: #f3f4f8; }}

  .ref-card {{
    position: absolute; bottom: 14px; left: 14px;
    width: 256px; z-index: 20;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    backdrop-filter: blur(12px);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.34);
    overflow: hidden;
    transition: width 0.2s ease;
  }}
  .ref-card.expanded {{ width: 420px; max-width: calc(100vw - 28px); }}
  .ref-card.hidden {{ display: none; }}
  .ref-head {{
    display: flex; align-items: center; justify-content: space-between;
    padding: 6px 9px;
    border-bottom: 1px solid var(--border);
    font-size: 10px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase;
    color: var(--muted);
  }}
  .ref-actions {{ display: flex; gap: 4px; }}
  .ref-actions button {{
    padding: 1px 6px; font-size: 11px; line-height: 1.4;
    border-radius: 5px; min-width: 22px;
  }}
  .ref-card video {{
    display: block; width: 100%; max-height: 360px; background: #111;
  }}
  .ref-foot {{
    display: flex; justify-content: space-between; align-items: center;
    padding: 5px 9px;
    font-size: 10px; color: var(--muted);
    border-top: 1px solid var(--border);
  }}
  .ref-foot a {{ color: #f3f4f8; text-decoration: none; opacity: 0.9; }}
  .ref-foot a:hover {{ text-decoration: underline; opacity: 1; }}
  @media (max-width: 760px) {{
    .ref-card {{ width: 196px; bottom: 52px; left: 10px; }}
    .ref-card.expanded {{ width: calc(100vw - 20px); }}
    .status {{ font-size: 10px; padding: 5px 10px; }}
  }}
</style>
<script type="importmap">
{{
  "imports": {{
    "three": "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"
  }}
}}
</script>
</head>
<body>
<div id="app">
  <canvas id="gl"></canvas>

  <div class="hud-title">
    <h1>Sheer Nylon — Studio PBR</h1>
    <p>MeshPhysicalMaterial PBR, procedural HDR softbox IBL, real soft self-shadows, 3D curled rims &amp; clearcoat liquid rivulets.</p>
    <span class="badge" id="mesh-badge">Loading Blender rig...</span>
  </div>

  <div class="panel">
    <div>
      <div class="sec">Interaction Mode</div>
      <div class="btn-grid">
        <button id="mode-pull" class="active">Pull &amp; Tear</button>
        <button id="mode-slash">Slash / Snag</button>
        <button id="mode-wet">Wet / Drip</button>
        <button id="mode-orbit">Orbit Camera</button>
      </div>
    </div>

    <div class="divider"></div>

    <div>
      <div class="sec">Leg Motion</div>
      <div class="btn-grid">
        <button id="mot-playful" class="sub-active">Playful</button>
        <button id="mot-cross">Cross Step</button>
        <button id="mot-gentle">Gentle</button>
        <button id="mot-pause">Pause</button>
      </div>
    </div>

    <div class="divider"></div>

    <div>
      <div class="sec">Camera Angle</div>
      <div class="btn-row3">
        <button id="cam-knee" class="sub-active">Knee</button>
        <button id="cam-full">Full Legs</button>
        <button id="cam-34">3/4 View</button>
      </div>
    </div>

    <div class="divider"></div>

    <div>
      <div class="sec">Demo &amp; Reset</div>
      <div class="btn-grid">
        <button id="btn-demo" class="primary">Play Demo</button>
        <button id="btn-reset">Reset Tights</button>
      </div>
      <button id="btn-ref-toggle" style="margin-top:5px;width:100%;" class="sub-active">Reference Video</button>
    </div>

    <div class="divider"></div>

    <div class="slider-row">
      <div class="slider-head"><span>Tear Amount</span><span id="val-tear">1.00</span></div>
      <input id="sl-tear" type="range" min="0" max="1.6" step="0.01" value="1.0" />
    </div>
    <div class="slider-row">
      <div class="slider-head"><span>Wet Amount</span><span id="val-wet">1.00</span></div>
      <input id="sl-wet" type="range" min="0" max="1.6" step="0.01" value="1.0" />
    </div>
    <div class="slider-row">
      <div class="slider-head"><span>Sheerness</span><span id="val-sheer">0.48</span></div>
      <input id="sl-sheer" type="range" min="0.10" max="0.90" step="0.01" value="0.48" />
    </div>
    <div class="slider-row">
      <div class="slider-head"><span>Brush Size</span><span id="val-brush">1.00</span></div>
      <input id="sl-brush" type="range" min="0.50" max="1.8" step="0.05" value="1.0" />
    </div>
  </div>

  <div class="ref-card" id="ref-card">
    <div class="ref-head">
      <span>Target Reference Video</span>
      <div class="ref-actions">
        <button id="btn-ref-size" title="Expand / shrink video">⤢</button>
        <button id="btn-ref-hide" title="Hide video">×</button>
      </div>
    </div>
    <video id="ref-video" src="./reference.mp4" controls loop muted playsinline preload="metadata"></video>
    <div class="ref-foot">
      <span>Side-by-side target</span>
      <a href="https://github.com/premlalpritish-wq/nylon-tear-demo" target="_blank" rel="noopener noreferrer">Source &amp; .blend ↗</a>
    </div>
  </div>

  <div class="status">
    <span class="dot" id="status-dot"></span>
    <span id="status-text">Ready</span>
    <span style="opacity:.3">|</span>
    <span class="hint">Left-drag: Pull/Paint · Right-drag: Orbit · Scroll: Zoom</span>
  </div>
</div>

<script type="module">
import * as THREE from 'three';
import {{ OrbitControls }} from 'three/addons/controls/OrbitControls.js';
import {{ GLTFLoader }} from 'three/addons/loaders/GLTFLoader.js';

const GLB_BASE64 = "{glb_b64}";

function base64ToArrayBuffer(b64) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}}

// ---- Renderer (Real PBR Tone Mapping + Soft Shadows!) ----
const canvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' }});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();

// ---- Procedural HDR Studio Softbox Environment Map (PMREMGenerator) ----
function buildStudioEnvironment() {{
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x28282e);

  function addPanel(w, h, pos, lookAt, hexColor, intensity) {{
    const col = new THREE.Color(hexColor).multiplyScalar(intensity);
    const mat = new THREE.MeshBasicMaterial({{ color: col, toneMapped: false, side: THREE.DoubleSide }});
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
    m.position.set(...pos);
    m.lookAt(...lookAt);
    envScene.add(m);
  }}

  // Tall vertical key softbox (produces silky vertical softbox reflections down thighs, knees & wet clearcoat!)
  addPanel(1.5, 4.8, [-2.4, 1.8, 3.0], [0, 0.5, 0], 0xfff7f0, 2.8);
  // Secondary narrow vertical strip on front-right for realistic wet droplet glints
  addPanel(0.75, 4.4, [2.6, 1.5, 2.5], [0, 0.5, 0], 0xffebe2, 2.1);
  // Soft overhead beauty softbox
  addPanel(4.2, 2.4, [0.0, 4.2, 0.6], [0, 0.5, 0], 0xfffaf6, 2.0);
  // Cool rim edge panel behind
  addPanel(3.4, 3.2, [0.4, 1.8, -3.5], [0, 0.5, 0], 0xdde6ff, 1.9);
  // Warm bounce floor
  addPanel(8.0, 8.0, [0.0, -1.6, 0.0], [0, 1.0, 0], 0x5c4f4c, 0.9);

  const envRT = pmrem.fromScene(envScene, 0.035);
  pmrem.dispose();
  return envRT.texture;
}}
scene.environment = buildStudioEnvironment();

// ---- Real Studio Lights + Soft Beauty-Overhead Self-Shadows ----
const keyLight = new THREE.DirectionalLight(0xfff4ec, 1.95);
keyLight.position.set(0.95, 3.4, 2.2);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
keyLight.shadow.camera.near = 0.5;
keyLight.shadow.camera.far = 7.5;
const sExt = 0.72;
keyLight.shadow.camera.left = -sExt;
keyLight.shadow.camera.right = sExt;
keyLight.shadow.camera.top = 1.25;
keyLight.shadow.camera.bottom = -0.15;
keyLight.shadow.bias = -0.0005;
keyLight.shadow.normalBias = 0.012;
keyLight.shadow.radius = 5.0;
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0xffebe4, 0.78);
fillLight.position.set(-2.2, 1.2, 2.0);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xdce6ff, 0.92);
rimLight.position.set(0.2, 1.4, -2.6);
scene.add(rimLight);

const hemiLight = new THREE.HemisphereLight(0xf6f3f2, 0x4b4240, 0.55);
scene.add(hemiLight);

// ---- Camera & Controls ----
const camera = new THREE.PerspectiveCamera(31, window.innerWidth / window.innerHeight, 0.05, 20);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.minDistance = 0.34;
controls.maxDistance = 3.5;
controls.maxPolarAngle = Math.PI * 0.54;
controls.minPolarAngle = Math.PI * 0.22;

const CAM_PRESETS = {{
  knee:   {{ pos: [0.02, 0.50, 0.94], target: [0.0, 0.49, 0.0] }},
  full:   {{ pos: [0.04, 0.49, 2.12], target: [0.0, 0.47, 0.0] }},
  view34: {{ pos: [0.68, 0.52, 1.30], target: [0.0, 0.47, 0.0] }},
}};
let camTween = null;

function applyCameraPreset(key, instant = false) {{
  const p = CAM_PRESETS[key];
  ['cam-knee', 'cam-full', 'cam-34'].forEach(id => document.getElementById(id).classList.remove('sub-active'));
  document.getElementById(key === 'view34' ? 'cam-34' : `cam-${{key}}`).classList.add('sub-active');
  if (instant) {{
    camera.position.set(...p.pos);
    controls.target.set(...p.target);
    controls.update();
    camTween = null;
  }} else {{
    camTween = {{
      startPos: camera.position.clone(),
      endPos: new THREE.Vector3(...p.pos),
      startTgt: controls.target.clone(),
      endTgt: new THREE.Vector3(...p.target),
      t: 0,
    }};
  }}
}}
applyCameraPreset('knee', true);

// ---- Real Shadow-Receiving Studio Floor ----
const floorMesh = new THREE.Mesh(
  new THREE.PlaneGeometry(4.0, 4.0),
  new THREE.ShadowMaterial({{ color: 0x101014, opacity: 0.22 }})
);
floorMesh.rotation.x = -Math.PI / 2;
floorMesh.receiveShadow = true;
scene.add(floorMesh);

// Subtle soft radial studio vignette under feet
const poolCanvas = document.createElement('canvas');
poolCanvas.width = 256; poolCanvas.height = 256;
const pctx = poolCanvas.getContext('2d');
const pg = pctx.createRadialGradient(128, 128, 8, 128, 128, 120);
pg.addColorStop(0.0, 'rgba(18, 18, 22, 0.24)');
pg.addColorStop(1.0, 'rgba(18, 18, 22, 0.0)');
pctx.fillStyle = pg; pctx.fillRect(0, 0, 256, 256);
const poolMesh = new THREE.Mesh(
  new THREE.PlaneGeometry(0.95, 0.72),
  new THREE.MeshBasicMaterial({{ map: new THREE.CanvasTexture(poolCanvas), transparent: true, depthWrite: false }})
);
poolMesh.rotation.x = -Math.PI / 2;
poolMesh.position.y = 0.0005;
scene.add(poolMesh);

// ---- Cursor Ring & Real PBR Chrome Tug-Hook ----
const cursorRing = new THREE.Mesh(
  new THREE.RingGeometry(0.015, 0.018, 32),
  new THREE.MeshBasicMaterial({{ color: 0xffffff, transparent: true, opacity: 0.62, side: THREE.DoubleSide, depthTest: false }})
);
cursorRing.visible = false;
cursorRing.renderOrder = 15;
scene.add(cursorRing);

const stylusGroup = new THREE.Group();
const stylusCurve = new THREE.CatmullRomCurve3([
  new THREE.Vector3(0.0, 0.0, 0.0),
  new THREE.Vector3(0.011, 0.007, 0.012),
  new THREE.Vector3(0.036, 0.028, 0.040),
  new THREE.Vector3(0.074, 0.070, 0.076),
  new THREE.Vector3(0.106, 0.115, 0.104),
]);
const stylusMat = new THREE.MeshStandardMaterial({{ color: 0xe6eaf2, metalness: 0.96, roughness: 0.12 }});
stylusGroup.add(
  new THREE.Mesh(new THREE.TubeGeometry(stylusCurve, 22, 0.0028, 10, false), stylusMat),
  new THREE.Mesh(new THREE.SphereGeometry(0.0042, 12, 10), stylusMat)
);
stylusGroup.visible = false;
stylusGroup.renderOrder = 14;
scene.add(stylusGroup);

// ---- Shared GLSL Noise & Organic Domain-Warped Liquid Function (ZERO vertical stripe grids!) ----
const GLSL_NOISE_AND_LIQUID = `
  float _h21(vec2 p) {{
    p = fract(p * vec2(127.1, 311.7));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
  }}
  float _vn(vec2 p) {{
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(
      mix(_h21(i), _h21(i + vec2(1.0, 0.0)), u.x),
      mix(_h21(i + vec2(0.0, 1.0)), _h21(i + vec2(1.0, 1.0)), u.x),
      u.y
    );
  }}
  float _fbm(vec2 p) {{
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 4; i++) {{
      v += a * _vn(p);
      p = p * 2.03 + vec2(13.7, 29.3);
      a *= 0.5;
    }}
    return v;
  }}

  // Organic domain-warped meandering rivulet ridges & clinging droplet beads (ZERO opaque blobs or ruler stripes!)
  float getOrganicLiquid(vec2 uv, float time, float wetMask) {{
    if (wetMask < 0.02) return 0.0;
    float ang = uv.x * 6.283185307;
    // Domain-warp seamlessly around cylinder circumference
    vec2 sp = vec2(cos(ang) * 4.4 + 7.2, sin(ang) * 4.4 + uv.y * 5.8);
    float warp = (_fbm(sp * 1.8) - 0.5) * 0.92;
    float flowY = uv.y * 5.2 - time * 0.24;
    // Primary & secondary meandering vertical rivulet filaments via abs(fbm - 0.5) contour ridges
    float rNoise1 = _fbm(vec2(cos(ang) * 14.0 + warp * 1.5, flowY * 0.55 + sin(ang) * 4.8));
    float rNoise2 = _fbm(vec2(cos(ang) * 22.0 - warp * 1.2 + 5.1, flowY * 0.72 + sin(ang) * 7.6));
    float breakup = smoothstep(0.20, 0.52, _fbm(vec2(cos(ang) * 6.0 + 3.4, uv.y * 4.6 - time * 0.14)));
    float riv1 = (1.0 - smoothstep(0.012, 0.068, abs(rNoise1 - 0.5))) * breakup;
    float riv2 = (1.0 - smoothstep(0.010, 0.056, abs(rNoise2 - 0.5))) * 0.76 * breakup;
    // Sparse glistening clinging droplet beads following the warped contour
    float dBead = _fbm(vec2(cos(ang) * 15.0 + warp * 1.6, uv.y * 22.0 - time * 0.42));
    float beads = smoothstep(0.66, 0.80, dBead) * (0.45 + 0.85 * breakup);
    float film = smoothstep(0.42, 0.74, _fbm(vec2(cos(ang) * 7.5 + warp, flowY * 0.65))) * 0.28;
    return clamp((riv1 * 1.05 + riv2 + beads * 1.15 + film) * smoothstep(0.05, 0.36, wetMask), 0.0, 1.45);
  }}
`;

// ---- Shared Uniforms ----
const sharedUniforms = {{
  uTearAmount: {{ value: 1.0 }},
  uWetAmount: {{ value: 1.0 }},
  uSheerness: {{ value: 0.48 }},
  uTime: {{ value: 0.0 }},
  uSkirtSway: {{ value: new THREE.Vector3(0.0, 0.0, 0.0) }},
}};

// ---- 1. Real PBR Pleated Tartan Skirt Material ----
const skirtMat = new THREE.MeshPhysicalMaterial({{
  side: THREE.DoubleSide,
  roughness: 0.84,
  metalness: 0.0,
  sheen: 0.42,
  sheenRoughness: 0.68,
  sheenColor: new THREE.Color(0xdcc8b8),
}});
skirtMat.customProgramCacheKey = () => 'nylon_pbr_skirt_v1';
skirtMat.onBeforeCompile = (shader) => {{
  shader.uniforms.uSkirtSway = sharedUniforms.uSkirtSway;
  shader.vertexShader = shader.vertexShader
    .replace('#include <common>', `#include <common>\nuniform vec3 uSkirtSway;\nvarying vec2 vSkirtUv;`)
    .replace('#include <begin_vertex>', `
      #include <begin_vertex>
      vSkirtUv = uv;
      float hemF = pow(clamp((1.04 - position.y) / 0.265, 0.0, 1.0), 1.5);
      transformed.xz *= (1.0 + hemF * 0.20);
      transformed.z += hemF * 0.036;
      transformed += vec3(uSkirtSway.x * 0.45, uSkirtSway.y, abs(uSkirtSway.x) * 0.55) * hemF;
    `);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <common>', `#include <common>\nvarying vec2 vSkirtUv;`)
    .replace('#include <map_fragment>', `
      #include <map_fragment>
      float su = fract(vSkirtUv.x * 14.0);
      float sv = fract(vSkirtUv.y * 3.8);
      // Symmetrical U & V woven tartan bands (espresso, chestnut, warm umber)
      float bandU = 1.0 - smoothstep(0.185, 0.215, abs(su - 0.25));
      float bandV = 1.0 - smoothstep(0.185, 0.215, abs(sv - 0.25));
      vec3 deepEspresso = vec3(0.032, 0.018, 0.015);
      vec3 chestnut     = vec3(0.088, 0.042, 0.032);
      vec3 warmUmber    = vec3(0.145, 0.068, 0.048);
      vec3 terracotta   = vec3(0.245, 0.082, 0.056);
      vec3 tanLine      = vec3(0.340, 0.235, 0.172);
      vec3 creamLine    = vec3(0.560, 0.430, 0.330);
      vec3 sc = mix(deepEspresso, chestnut, max(bandU, bandV));
      sc = mix(sc, warmUmber, bandU * bandV);
      // Terracotta twin accents
      float tcU = max(1.0 - smoothstep(0.016, 0.028, abs(su - 0.67)), 1.0 - smoothstep(0.016, 0.028, abs(su - 0.83)));
      float tcV = max(1.0 - smoothstep(0.016, 0.028, abs(sv - 0.67)), 1.0 - smoothstep(0.016, 0.028, abs(sv - 0.83)));
      sc = mix(sc, terracotta, max(tcU, tcV) * 0.65);
      // Crisp tan pinstripe & muted cream overcheck
      float tnU = 1.0 - smoothstep(0.009, 0.018, abs(su - 0.25));
      float tnV = 1.0 - smoothstep(0.009, 0.018, abs(sv - 0.25));
      sc = mix(sc, tanLine, max(tnU, tnV) * 0.78);
      float crU = 1.0 - smoothstep(0.011, 0.021, abs(su - 0.75));
      float crV = 1.0 - smoothstep(0.011, 0.021, abs(sv - 0.75));
      sc = mix(sc, creamLine, max(crU, crV) * 0.90);
      sc *= 0.94 + 0.06 * sin(vSkirtUv.x * 420.0) * sin(vSkirtUv.y * 160.0);
      diffuseColor.rgb = sc;
    `);
}};

// Dark matte shorty/hip volume under skirt
const pelvisCapMat = new THREE.MeshStandardMaterial({{ color: 0x18171c, roughness: 0.92, metalness: 0.0 }});

// ---- 2. Real PBR Inner Bare Skin Material Factory ----
function createSkinMaterial(damageTex) {{
  const mat = new THREE.MeshPhysicalMaterial({{
    roughness: 0.44,
    metalness: 0.0,
    sheen: 0.30,
    sheenRoughness: 0.68,
    sheenColor: new THREE.Color(0xffc8bc),
    clearcoat: 1.0,
    clearcoatRoughness: 0.055,
  }});
  mat.customProgramCacheKey = () => 'nylon_pbr_skin_v1';
  mat.onBeforeCompile = (shader) => {{
    shader.uniforms.uDamageMap = {{ value: damageTex }};
    shader.uniforms.uTearAmount = sharedUniforms.uTearAmount;
    shader.uniforms.uWetAmount = sharedUniforms.uWetAmount;
    shader.uniforms.uTime = sharedUniforms.uTime;

    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `
        #include <common>
        varying vec2 vLegUv;
        varying vec3 vRestPos;
        varying vec3 vRestNormal;
      `)
      .replace('#include <begin_vertex>', `
        #include <begin_vertex>
        vLegUv = uv;
        vRestPos = position;
        vRestNormal = normal;
      `);

    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `
        #include <common>
        uniform sampler2D uDamageMap;
        uniform float uTearAmount;
        uniform float uWetAmount;
        uniform float uTime;
        varying vec2 vLegUv;
        varying vec3 vRestPos;
        varying vec3 vRestNormal;
        ${{GLSL_NOISE_AND_LIQUID}}
      `)
      .replace('#include <map_fragment>', `
        #include <map_fragment>
        vec3 _dmgS = texture2D(uDamageMap, vLegUv).rgb;
        float _wetS = clamp(_dmgS.g * uWetAmount, 0.0, 1.2);
        float _hLiqS = getOrganicLiquid(vLegUv, uTime, _wetS);
        float _liqEdgeS = smoothstep(0.22, 0.56, _hLiqS);

        // Luminous warm peach skin with healthy glowing rosy-coral knees (real PBR lighting!)
        vec3 _skinCream = vec3(0.76, 0.48, 0.38);
        vec3 _skinBlush = vec3(0.84, 0.32, 0.28);
        float _ry = vRestPos.y;
        float _rx = abs(vRestPos.x);
        float _front = smoothstep(0.08, 0.85, vRestNormal.z);
        float _blush = exp(-pow((_ry - 0.502) / 0.068, 2.0)) * _front * (0.45 + 0.55 * exp(-pow(_rx / 0.036, 2.0))) * 0.65;
        float _footBlush = exp(-pow((_ry - 0.035) / 0.075, 2.0)) * 0.24;

        float _angS = vLegUv.x * 6.283185307;
        vec2 _smS = vec2(cos(_angS) * 4.0 + 9.0, sin(_angS) * 4.0 + vLegUv.y * 16.0);

        // Subtle directional rim cast shadow from raised curled nylon edge onto bare skin inside holes!
        float _tHere = _dmgS.r * uTearAmount;
        float _tShift = texture2D(uDamageMap, vLegUv + vec2(-0.0085, 0.004)).r * uTearAmount;
        float _rimShadow = clamp((_tHere - _tShift) * 2.1, 0.0, 1.0) * smoothstep(0.42, 0.56, _tHere) * 0.34;
        float _rimAO = smoothstep(0.44, 0.52, _tHere) * (1.0 - smoothstep(0.52, 0.64, _tHere)) * 0.22;

        vec3 _sc = mix(_skinCream, _skinBlush, _blush);
        _sc = mix(_sc, vec3(0.74, 0.34, 0.29), _footBlush);
        _sc *= (0.97 + 0.06 * _vn(_smS * 14.0));
        _sc *= (1.0 - _liqEdgeS * 0.07 - _rimShadow - _rimAO);
        diffuseColor.rgb = _sc;
      `)
      .replace('#include <roughnessmap_fragment>', `
        #include <roughnessmap_fragment>
        roughnessFactor = mix(0.45, 0.16, _liqEdgeS);
      `)
      .replace('#include <lights_physical_fragment>', `
        #include <lights_physical_fragment>
        #ifdef USE_CLEARCOAT
          material.clearcoat = _liqEdgeS * 0.95;
          material.clearcoatRoughness = 0.045;
        #endif
      `)
      .replace('#include <clearcoat_normal_fragment_maps>', `
        #include <clearcoat_normal_fragment_maps>
        #ifdef USE_CLEARCOAT
          float _epsS = 0.0022;
          float _hSR = getOrganicLiquid(vLegUv + vec2(_epsS, 0.0), uTime, _wetS);
          float _hSD = getOrganicLiquid(vLegUv + vec2(0.0, _epsS), uTime, _wetS);
          clearcoatNormal = normalize(clearcoatNormal + vec3((_hLiqS - _hSR) * 4.5, (_hSD - _hLiqS) * 3.8, 0.0) * _liqEdgeS);
        #endif
      `);
  }};
  return mat;
}}

// ---- 3. Real PBR Outer Sheer Charcoal-Smoke Nylon Sleeve Factory ----
function createNylonMaterial(damageTex, detailTex, pullUniforms) {{
  const mat = new THREE.MeshPhysicalMaterial({{
    transparent: true,
    depthWrite: false,
    side: THREE.FrontSide,
    roughness: 0.44,
    metalness: 0.0,
    sheen: 0.52,
    sheenRoughness: 0.48,
    sheenColor: new THREE.Color(0x9aa0b2),
    clearcoat: 1.0,
    clearcoatRoughness: 0.042,
  }});
  mat.customProgramCacheKey = () => 'nylon_pbr_sleeve_v1';
  mat.onBeforeCompile = (shader) => {{
    shader.uniforms.uDamageMap = {{ value: damageTex }};
    shader.uniforms.uDetailMap = {{ value: detailTex }};
    shader.uniforms.uTearAmount = sharedUniforms.uTearAmount;
    shader.uniforms.uWetAmount = sharedUniforms.uWetAmount;
    shader.uniforms.uSheerness = sharedUniforms.uSheerness;
    shader.uniforms.uTime = sharedUniforms.uTime;
    shader.uniforms.uPullOriginW = pullUniforms.uPullOriginW;
    shader.uniforms.uPullDeltaW = pullUniforms.uPullDeltaW;
    shader.uniforms.uPullRadius = pullUniforms.uPullRadius;
    shader.uniforms.uPullActive = pullUniforms.uPullActive;
    shader.uniforms.uPullUv = pullUniforms.uPullUv;
    shader.uniforms.uPullUvDelta = pullUniforms.uPullUvDelta;
    shader.uniforms.uPullStrain = pullUniforms.uPullStrain;
    shader.uniforms.uKneeBend = pullUniforms.uKneeBend;

    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `
        #include <common>
        uniform sampler2D uDamageMap;
        uniform float uTearAmount;
        uniform vec3 uPullOriginW;
        uniform vec3 uPullDeltaW;
        uniform float uPullRadius;
        uniform float uPullActive;
        varying vec2 vNylUv;
        varying vec3 vRestPos;
        varying vec3 vRestNormal;
        varying float vStretch;
      `)
      .replace('#include <begin_vertex>', `
        #include <begin_vertex>
        vNylUv = uv;
        vRestPos = position;
        vRestNormal = normal;
        // Offset sleeve +1.8mm outside bare skin + 3D physical curled tear rim lift (+1.6mm)!
        float _tV = texture2D(uDamageMap, uv).r * uTearAmount;
        float _rimLift = smoothstep(0.43, 0.495, _tV) * (1.0 - smoothstep(0.505, 0.56, _tV));
        transformed += normal * (0.0018 + _rimLift * 0.0016);
      `)
      .replace('#include <project_vertex>', `
        vec4 mvPosition = vec4( transformed, 1.0 );
        #ifdef USE_INSTANCING
          mvPosition = instanceMatrix * mvPosition;
        #endif
        vec4 _wpPull = modelMatrix * mvPosition;
        float _stretch = 0.0;
        if ( uPullActive > 0.001 ) {{
          vec3 _d = _wpPull.xyz - uPullOriginW;
          float _nd = length(_d) / max(uPullRadius, 0.001);
          float _bell = exp(-_nd * _nd * 2.25);
          float _pinch = mix(_bell, pow(_bell, 0.60), 0.30);
          float _da = _pinch * uPullActive;
          // Prevent inward poke-through of inner bare skin mesh when pulling sideways!
          vec3 _wN = normalize(mat3(modelMatrix) * objectNormal);
          vec3 _pullVec = uPullDeltaW;
          float _inward = dot(_pullVec, _wN);
          if (_inward < 0.0) _pullVec -= _wN * _inward * 1.15;
          _wpPull.xyz += _pullVec * _da;
          _stretch = clamp(_da * length(uPullDeltaW) * 18.0, 0.0, 1.0);
        }}
        vStretch = _stretch;
        mvPosition = viewMatrix * _wpPull;
        gl_Position = projectionMatrix * mvPosition;
      `);

    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `
        #include <common>
        uniform sampler2D uDamageMap;
        uniform sampler2D uDetailMap;
        uniform float uTearAmount;
        uniform float uWetAmount;
        uniform float uSheerness;
        uniform float uTime;
        uniform vec2 uPullUv;
        uniform vec2 uPullUvDelta;
        uniform float uPullStrain;
        uniform float uKneeBend;
        varying vec2 vNylUv;
        varying vec3 vRestPos;
        varying vec3 vRestNormal;
        varying float vStretch;
        ${{GLSL_NOISE_AND_LIQUID}}
      `)
      .replace('#include <map_fragment>', `
        #include <map_fragment>
        // Live UV-warp pull-to-stretch
        vec2 _uv = vNylUv;
        float _dPU = abs(_uv.x - uPullUv.x);
        _dPU = min(_dPU, 1.0 - _dPU);
        float _warpF = exp(-pow(length(vec2(_dPU * 2.2, _uv.y - uPullUv.y)) / 0.14, 2.0)) * clamp(uPullStrain, 0.0, 1.0);
        _uv -= uPullUvDelta * _warpF * 0.42;

        vec3 _dmg = texture2D(uDamageMap, _uv).rgb;
        vec3 _det = texture2D(uDetailMap, _uv).rgb;
        float _tearRaw = clamp(_dmg.r * uTearAmount, 0.0, 1.4);
        float _wetRaw  = clamp(_dmg.g * uWetAmount,  0.0, 1.4);
        float _ladGlow = clamp(_dmg.b * uTearAmount, 0.0, 1.2);
        float _stray   = clamp(_det.r * uTearAmount, 0.0, 1.0);
        float _rFolds  = clamp(_det.g * uTearAmount, 0.0, 1.0);
        float _tapRuns = clamp(_det.b * uTearAmount, 0.0, 1.2);

        // Live straining snag opening right inside the elastic tent before snap!
        float _snagD = length(vec2(_dPU * 2.0, (vNylUv.y - uPullUv.y) * 1.15));
        float _liveSnag = smoothstep(0.055 * uPullStrain + 0.002, 0.008, _snagD) * smoothstep(0.42, 0.95, uPullStrain);
        _tearRaw = max(_tearRaw, _liveSnag * 0.92);

        float _ang = _uv.x * 6.283185307;
        vec2 _sm = vec2(cos(_ang) * 4.0 + 9.0, sin(_ang) * 4.0 + _uv.y * 16.0);

        // Subtle interlocking micro-knit (ZERO moire banding!)
        float _fwU = fwidth(_uv.x * 260.0);
        float _fwY = fwidth(_uv.y * 560.0);
        float _course = 0.5 + 0.5 * cos(_uv.y * 6.283185307 * 560.0);
        float _wale   = 0.5 + 0.5 * cos(_uv.x * 6.283185307 * 260.0);
        float _knit = mix(mix(0.96, 1.0, _course * 0.65 + _wale * 0.35), 0.985, smoothstep(0.28, 0.95, max(_fwU, _fwY)));

        // Organic pinched tear hole, curled micro-rim & soft stretch veil
        float _eN = (_fbm(_sm * 3.2) - 0.5) * 0.095 + (_vn(_sm * 14.0) - 0.5) * 0.035;
        float _tField = _tearRaw + _eN * smoothstep(0.08, 0.28, _tearRaw);
        float _holeM = smoothstep(0.495, 0.530, _tField);
        float _rimM  = smoothstep(0.454, 0.496, _tField) * (1.0 - smoothstep(0.514, 0.550, _tField));
        float _veilM = smoothstep(0.32, 0.46, _tField) * (1.0 - smoothstep(0.46, 0.50, _tField));

        // Tapered needle-tip ladder runs with horizontal rungs (STRICTLY masked outside open holes!)
        float _rungW = smoothstep(0.42, 0.86, 0.5 + 0.5 * cos(_uv.y * 6.283185307 * 340.0));
        float _rCore = smoothstep(0.22, 0.58, _tapRuns);
        float _rBord = smoothstep(0.09, 0.24, _tapRuns) * (1.0 - smoothstep(0.28, 0.48, _tapRuns));
        float _wispy = smoothstep(0.56, 0.72, _fbm(vec2(sin(_ang) * 34.0 + cos(_ang) * 48.0, _uv.y * 1.9))) * smoothstep(0.08, 0.35, _ladGlow);
        float _ladOpen = clamp(_rCore + _wispy * 0.42, 0.0, 1.0) * (1.0 - _holeM);
        float _ladRungs = _ladOpen * _rungW;

        // Organic domain-warped liquid film & clearcoat mask (ZERO ruler-straight stripes!)
        float _hLiqN = getOrganicLiquid(vNylUv, uTime, _wetRaw);
        float _liqEdgeN = smoothstep(0.22, 0.54, _hLiqN);

        // Fresnel-driven sheer charcoal-smoke translucency (using real Three.js view-space normal & viewDir!)
        vec3 _vN = normalize(vNormal);
        vec3 _vV = normalize(vViewPosition);
        float _ndv = clamp(dot(_vN, _vV), 0.0, 1.0);
        float _centerA = mix(0.88, 0.46, uSheerness);
        float _kneeSheer = exp(-pow((vRestPos.y - 0.502) / 0.064, 2.0)) * smoothstep(0.10, 0.85, vRestNormal.z) * 0.16;
        float _alpha = mix(0.97, max(0.30, _centerA - _kneeSheer), pow(_ndv, 1.32)) * _knit;

        float _sThin = clamp(vStretch * 0.82 + _warpF * 0.35, 0.0, 0.78);
        _alpha *= (1.0 - _sThin * 0.58);
        _alpha = mix(_alpha, mix(0.03, 0.28, _rungW), _ladOpen * 0.90);
        _alpha = max(_alpha, _rBord * (1.0 - _holeM) * 0.62);
        _alpha = max(_alpha, _veilM * 0.54);
        // Subtle damp clinging darkening (keeps wet nylon silky smoky-charcoal, NOT pitch black!)
        _alpha = mix(_alpha, min(0.91, _alpha * 1.12 + 0.03), clamp(_wetRaw * 0.35 + _liqEdgeN * 0.42, 0.0, 1.0));

        // Cut clean hole — keep delicate corner-biased wispy fibers & curled rim!
        _alpha = mix(_alpha, 0.0, _holeM);
        _alpha = max(_alpha, _stray * 0.48);
        _alpha = max(_alpha, _rimM * 0.90);
        if (_alpha < 0.004) discard;

        // Velvety sheer dark charcoal-black nylon (matches Blender Round 6/7 palette)
        vec3 _cSmoke = vec3(0.014, 0.014, 0.020);
        vec3 _cStr   = vec3(0.21, 0.19, 0.21);
        vec3 _cWet   = vec3(0.007, 0.008, 0.012);
        vec3 _cRim   = vec3(0.005, 0.005, 0.008);
        vec3 _cRung  = vec3(0.30, 0.25, 0.24);

        vec3 _col = mix(_cSmoke, _cStr, max(_sThin * 0.68, _veilM * 0.50));
        _col = mix(_col, _cWet, clamp(_wetRaw * 0.40 + _liqEdgeN * 0.50, 0.0, 1.0));
        _col = mix(_col, _cRung, _ladRungs * 0.62);
        _col = mix(_col, _cRim, max(_rimM * 0.94, _rBord * (1.0 - _holeM) * 0.72));
        _col = mix(_col, _cRim, _stray * 0.85);
        _col *= (0.97 + 0.07 * _rFolds);

        diffuseColor.rgb = _col;
        diffuseColor.a = _alpha;
      `)
      .replace('#include <roughnessmap_fragment>', `
        #include <roughnessmap_fragment>
        roughnessFactor = mix(0.44, 0.10, _liqEdgeN);
        roughnessFactor = mix(roughnessFactor, 0.58, _sThin);
      `)
      .replace('#include <normal_fragment_maps>', `
        #include <normal_fragment_maps>
        // Gathered radial rim micro-folds + ultra-subtle knee-bend horizontal ripples!
        float _fgX = (texture2D(uDetailMap, _uv + vec2(0.0018, 0.0)).g - _rFolds);
        float _fgY = (texture2D(uDetailMap, _uv + vec2(0.0, 0.0018)).g - _rFolds);
        float _kZone = exp(-pow((vRestPos.y - 0.502) / 0.075, 2.0)) * (0.12 + uKneeBend * 1.45);
        float _aZone = exp(-pow((vRestPos.y - 0.125) / 0.060, 2.0)) * 0.50;
        float _wSlope = cos(vRestPos.y * 135.0 + sin(_ang * 2.0) * 0.65) * 0.042 * clamp(_kZone + _aZone, 0.0, 1.2);
        normal = normalize(normal + vec3(-_fgX * 2.4, _fgY * 2.0 + _wSlope, 0.0));
      `)
      .replace('#include <lights_physical_fragment>', `
        #include <lights_physical_fragment>
        #ifdef USE_CLEARCOAT
          material.clearcoat = _liqEdgeN * (1.0 - _holeM * 0.88) * 1.0;
          material.clearcoatRoughness = 0.042;
        #endif
      `)
      .replace('#include <clearcoat_normal_fragment_maps>', `
        #include <clearcoat_normal_fragment_maps>
        #ifdef USE_CLEARCOAT
          float _epsN = 0.0022;
          float _hNR = getOrganicLiquid(vNylUv + vec2(_epsN, 0.0), uTime, _wetRaw);
          float _hND = getOrganicLiquid(vNylUv + vec2(0.0, _epsN), uTime, _wetRaw);
          clearcoatNormal = normalize(clearcoatNormal + vec3((_hLiqN - _hNR) * 5.0, (_hND - _hLiqN) * 4.2, 0.0) * _liqEdgeN);
        #endif
      `);
  }};
  return mat;
}}

// ---- Dual 1024x1024 Persistent Canvases ----
const TEX_SIZE = 1024;
const legEntries = [];

function makeCanvasTex() {{
  const c = document.createElement('canvas');
  c.width = TEX_SIZE; c.height = TEX_SIZE;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, TEX_SIZE, TEX_SIZE);
  const tex = new THREE.CanvasTexture(c);
  tex.flipY = false;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return {{ canvas: c, ctx, tex }};
}}

function drawWrapped(ctx, fn) {{
  for (const sx of [-TEX_SIZE, 0, TEX_SIZE]) {{
    ctx.save(); ctx.translate(sx, 0); fn(); ctx.restore();
  }}
}}

function buildOrganicTearPath(ctx, cx, cy, rx, ry, seed = 0) {{
  const pts = 22;
  ctx.beginPath();
  for (let i = 0; i <= pts; i++) {{
    const a = (i / pts) * Math.PI * 2;
    const ca = Math.cos(a), sa = Math.sin(a);
    const pinch = 1.0 - 0.18 * Math.pow(Math.abs(sa), 2.4);
    const wob = 1.0 + 0.12 * Math.sin(a * 3.0 + seed * 1.7) + 0.08 * Math.cos(a * 5.0 - seed * 2.3);
    const px = cx + ca * rx * pinch * wob;
    const py = cy + sa * ry * (1.0 + 0.10 * Math.sin(a * 2.0 + seed * 0.9));
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }}
  ctx.closePath();
}}

function stampEllipseChannel(ctx, cx, cy, rx, ry, colorRGB, strength) {{
  ctx.save(); ctx.globalCompositeOperation = 'lighten';
  drawWrapped(ctx, () => {{
    ctx.save(); ctx.translate(cx, cy); ctx.scale(rx, ry);
    const g = ctx.createRadialGradient(0, 0, 0.12, 0, 0, 1.0);
    g.addColorStop(0.0, `rgba(${{colorRGB}}, ${{strength}})`);
    g.addColorStop(0.62, `rgba(${{colorRGB}}, ${{strength * 0.85}})`);
    g.addColorStop(1.0, `rgba(${{colorRGB}}, 0)`);
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, 1.0, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }});
  ctx.restore();
}}

let tearSeed = 1;
function stampOrganicTear(entry, uv, scale = 1.0, rxMult = 1.0, ryMult = 1.0, withWet = true) {{
  const seed = (tearSeed++) * 1.618;
  const cx = uv.x * TEX_SIZE, cy = uv.y * TEX_SIZE;
  const rx = 52 * scale * rxMult, ry = 54 * scale * ryMult;
  const {{ dmg, det }} = entry;

  dmg.ctx.save(); dmg.ctx.globalCompositeOperation = 'lighten';
  drawWrapped(dmg.ctx, () => {{
    dmg.ctx.filter = 'blur(7px)';
    buildOrganicTearPath(dmg.ctx, cx, cy, rx * 1.18, ry * 1.20, seed);
    dmg.ctx.fillStyle = 'rgba(255, 0, 0, 0.42)'; dmg.ctx.fill();
    dmg.ctx.filter = 'blur(2.5px)';
    buildOrganicTearPath(dmg.ctx, cx, cy, rx * 0.96, ry * 0.96, seed);
    dmg.ctx.fillStyle = 'rgba(255, 0, 0, 0.98)'; dmg.ctx.fill();
    dmg.ctx.filter = 'none';
  }});
  dmg.ctx.restore();

  stampEllipseChannel(dmg.ctx, cx, cy - 18 * scale, 56 * scale * rxMult, 260 * scale, '0, 0, 255', 0.80);
  if (withWet) {{
    stampEllipseChannel(dmg.ctx, cx, cy + 120 * scale, 82 * scale, 275 * scale, '0, 255, 0', 0.98);
    stampEllipseChannel(dmg.ctx, cx + Math.sin(seed) * 18, cy + 32 * scale, 56 * scale, 92 * scale, '0, 255, 0', 0.88);
  }}

  det.ctx.save(); det.ctx.globalCompositeOperation = 'lighten'; det.ctx.lineCap = 'round';
  // Corner-biased delicate wispy fibers (keeps bare skin center clean!)
  drawWrapped(det.ctx, () => {{
    const numThreads = 5 + (tearSeed % 2);
    for (let i = 0; i < numThreads; i++) {{
      const s = seed + i * 2.13, side = (i % 2 === 0) ? -1 : 1;
      const cornerBias = (i % 2 === 0) ? -0.68 : 0.68;
      const startY = cy + (cornerBias + Math.sin(s * 1.7) * 0.18) * ry;
      const endY = startY + (Math.cos(s * 2.3) * 0.22) * ry;
      const x1 = cx + side * rx * (0.76 + 0.24 * Math.abs(Math.sin(s)));
      const x2 = cx + side * rx * (-0.06 + 0.36 * Math.cos(s));
      const cpx = (x1 + x2) * 0.5 + Math.sin(s * 3.1) * rx * 0.18;
      const cpy = (startY + endY) * 0.5 + Math.cos(s * 2.7) * ry * 0.28;
      det.ctx.beginPath(); det.ctx.moveTo(x1, startY); det.ctx.quadraticCurveTo(cpx, cpy, x2, endY);
      det.ctx.strokeStyle = `rgba(255, 0, 0, ${{0.38 + 0.24 * Math.abs(Math.sin(s * 4.1))}})`;
      det.ctx.lineWidth = 0.65 + (i % 2) * 0.35;
      det.ctx.stroke();
    }}
  }});
  // Soft blurred gathered rim micro-folds
  drawWrapped(det.ctx, () => {{
    det.ctx.filter = 'blur(3.2px)';
    for (let i = 0; i < 22; i++) {{
      const a = (i / 22) * Math.PI * 2 + Math.sin(seed + i) * 0.09;
      det.ctx.beginPath();
      det.ctx.moveTo(cx + Math.cos(a) * rx * 0.90, cy + Math.sin(a) * ry * 0.90);
      det.ctx.lineTo(cx + Math.cos(a) * rx * (1.24 + 0.20 * Math.abs(Math.sin(i * 3.7 + seed))), cy + Math.sin(a) * ry * (1.24 + 0.20 * Math.abs(Math.sin(i * 3.7 + seed))));
      det.ctx.strokeStyle = `rgba(0, 255, 0, ${{0.28 + 0.24 * Math.abs(Math.cos(i * 2.1))}})`;
      det.ctx.lineWidth = 3.2 + (i % 2) * 1.4;
      det.ctx.stroke();
    }}
    det.ctx.filter = 'none';
  }});
  // Individual tapered jagged needle-tip ladder runs
  drawWrapped(det.ctx, () => {{
    const runs = 7 + (tearSeed % 3);
    for (let i = 0; i < runs; i++) {{
      const s = seed + i * 3.17, offX = (Math.sin(s * 1.9) * 0.82) * rx;
      const dir = (i % 2 === 0) ? -1 : 1;
      const len = (175 + 185 * Math.abs(Math.cos(s * 2.7))) * scale;
      const wBase = (5.5 + 8.5 * Math.abs(Math.sin(s * 4.3))) * scale;
      const sway = Math.sin(s * 5.1) * 14.0;
      const rx0 = cx + offX, ry0 = cy + dir * ry * 0.45, ry1 = ry0 + dir * len;
      det.ctx.beginPath();
      det.ctx.moveTo(rx0 - wBase * 0.5, ry0);
      det.ctx.quadraticCurveTo(rx0 + sway - wBase * 0.22, (ry0 + ry1) * 0.5, rx0 + sway * 1.1, ry1);
      det.ctx.quadraticCurveTo(rx0 + sway + wBase * 0.22, (ry0 + ry1) * 0.5, rx0 + wBase * 0.5, ry0);
      det.ctx.closePath();
      const lg = det.ctx.createLinearGradient(0, ry0, 0, ry1);
      lg.addColorStop(0.0, 'rgba(0, 0, 255, 0.96)');
      lg.addColorStop(0.55, 'rgba(0, 0, 255, 0.72)');
      lg.addColorStop(1.0, 'rgba(0, 0, 255, 0.0)');
      det.ctx.fillStyle = lg; det.ctx.fill();
    }}
  }});
  det.ctx.restore();
  dmg.tex.needsUpdate = true; det.tex.needsUpdate = true;
}}

function stampSnag(entry, uv, mode, scale = 1.0, strength = 0.88, openSmallRip = false) {{
  const cx = uv.x * TEX_SIZE, cy = uv.y * TEX_SIZE;
  const {{ dmg, det }} = entry;
  if (mode === 'slash') {{
    if (openSmallRip) {{ stampOrganicTear(entry, uv, scale * 0.58, 0.78, 0.82, true); return; }}
    stampEllipseChannel(dmg.ctx, cx, cy, 32 * scale, 185 * scale, '0, 0, 255', strength * 0.78);
    stampEllipseChannel(dmg.ctx, cx, cy + 75 * scale, 58 * scale, 175 * scale, '0, 255, 0', strength * 0.92);
    det.ctx.save(); det.ctx.globalCompositeOperation = 'lighten';
    drawWrapped(det.ctx, () => {{
      const s = (tearSeed++) * 1.3;
      det.ctx.beginPath();
      det.ctx.moveTo(cx - 3.5 * scale, cy - 56 * scale);
      det.ctx.lineTo(cx + Math.sin(s) * 4, cy + 84 * scale);
      det.ctx.strokeStyle = 'rgba(0, 0, 255, 0.85)';
      det.ctx.lineWidth = 5.5 * scale; det.ctx.stroke();
    }});
    det.ctx.restore();
  }} else if (mode === 'wet') {{
    stampEllipseChannel(dmg.ctx, cx, cy + 56 * scale, 74 * scale, 195 * scale, '0, 255, 0', strength * 0.98);
  }}
  dmg.tex.needsUpdate = true; det.tex.needsUpdate = true;
}}

function resetAll() {{
  for (const e of legEntries) {{
    for (const c of [e.dmg, e.det]) {{
      c.ctx.globalCompositeOperation = 'source-over';
      c.ctx.fillStyle = '#000000';
      c.ctx.fillRect(0, 0, TEX_SIZE, TEX_SIZE);
      c.tex.needsUpdate = true;
    }}
    e.pullUniforms.uPullActive.value = 0;
    e.pullUniforms.uPullDeltaW.value.set(0, 0, 0);
    e.pullUniforms.uPullStrain.value = 0;
    e.pullUniforms.uPullUvDelta.value.set(0, 0);
    e.rebound = 0;
  }}
  stylusGroup.visible = false;
  setStatus('Tights reset — intact');
}}

// ---- Load Rigged Blender GLB ----
let rightLegEntry = null, leftLegEntry = null, totalTris = 0;
const rigBones = {{}}, boneRestLocalQ = {{}}, boneRestWorldQ = {{}}, boneRestLocalP = {{}};
const REST_M = new THREE.Matrix4();
function makeLegBasisQuat(dirW, frontW) {{
  const yAxis = dirW.clone().normalize();
  const xAxis = new THREE.Vector3().crossVectors(yAxis, frontW).normalize();
  const zAxis = new THREE.Vector3().crossVectors(xAxis, yAxis).normalize();
  REST_M.makeBasis(xAxis, yAxis, zAxis);
  return new THREE.Quaternion().setFromRotationMatrix(REST_M);
}}
const Q_REST_DOWN_INV = makeLegBasisQuat(new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, 0, 1)).invert();

new GLTFLoader().parse(
  base64ToArrayBuffer(GLB_BASE64),
  '',
  (gltf) => {{
    gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse((obj) => {{
      if (obj.isBone) {{
        const n = obj.name.toLowerCase();
        if (n.includes('pelvis')) rigBones.Pelvis = obj;
        else if (n.includes('thigh') && n.endsWith('r')) rigBones.ThighR = obj;
        else if (n.includes('shin') && n.endsWith('r')) rigBones.ShinR = obj;
        else if (n.includes('foot') && n.endsWith('r')) rigBones.FootR = obj;
        else if (n.includes('thigh') && n.endsWith('l')) rigBones.ThighL = obj;
        else if (n.includes('shin') && n.endsWith('l')) rigBones.ShinL = obj;
        else if (n.includes('foot') && n.endsWith('l')) rigBones.FootL = obj;
      }}
    }});
    for (const [k, b] of Object.entries(rigBones)) {{
      boneRestLocalQ[k] = b.quaternion.clone();
      boneRestLocalP[k] = b.position.clone();
      boneRestWorldQ[k] = b.getWorldQuaternion(new THREE.Quaternion());
    }}

    const meshes = [];
    gltf.scene.traverse((obj) => {{ if (obj.isMesh) meshes.push(obj); }});

    for (const obj of meshes) {{
      const idxCount = obj.geometry.index ? obj.geometry.index.count : obj.geometry.attributes.position.count;
      totalTris += Math.round(idxCount / 3);
      obj.frustumCulled = false;

      if (obj.name.includes('Skirt')) {{
        obj.material = skirtMat;
        obj.castShadow = true; obj.receiveShadow = true;
        continue;
      }}
      if (obj.name.includes('PelvisCap')) {{
        obj.material = pelvisCapMat;
        obj.castShadow = true; obj.receiveShadow = true;
        continue;
      }}

      const dmg = makeCanvasTex();
      const det = makeCanvasTex();
      obj.material = createSkinMaterial(dmg.tex);
      obj.castShadow = true; obj.receiveShadow = true;
      obj.renderOrder = 1;

      const pullUniforms = {{
        uPullOriginW: {{ value: new THREE.Vector3() }},
        uPullDeltaW: {{ value: new THREE.Vector3() }},
        uPullRadius: {{ value: 0.088 }},
        uPullActive: {{ value: 0.0 }},
        uPullUv: {{ value: new THREE.Vector2(0.0, 0.5) }},
        uPullUvDelta: {{ value: new THREE.Vector2(0.0, 0.0) }},
        uPullStrain: {{ value: 0.0 }},
        uKneeBend: {{ value: 0.0 }},
      }};
      const nylonMat = createNylonMaterial(dmg.tex, det.tex, pullUniforms);
      let nylonMesh;
      if (obj.isSkinnedMesh) {{
        nylonMesh = new THREE.SkinnedMesh(obj.geometry, nylonMat);
        nylonMesh.bind(obj.skeleton, obj.bindMatrix);
        obj.parent.add(nylonMesh);
      }} else {{
        nylonMesh = new THREE.Mesh(obj.geometry, nylonMat);
        obj.add(nylonMesh);
      }}
      nylonMesh.name = obj.name + '_Nylon';
      nylonMesh.frustumCulled = false;
      nylonMesh.castShadow = false;
      nylonMesh.receiveShadow = true;
      nylonMesh.renderOrder = 2;

      const entry = {{ skinMesh: obj, nylonMesh, dmg, det, pullUniforms, rebound: 0 }};
      legEntries.push(entry);
      if (obj.name.includes('Right')) rightLegEntry = entry;
      if (obj.name.includes('Left')) leftLegEntry = entry;
    }}

    scene.add(gltf.scene);
    document.getElementById('mesh-badge').textContent = `Blender GLB · ${{totalTris.toLocaleString()}} tris`;
    setStatus('Studio PBR ready — pull & stretch nylon or press Play Demo');
  }},
  (err) => {{
    console.error('GLB load failed:', err);
    document.getElementById('mesh-badge').textContent = 'Load failed';
    setStatus('Error loading Blender rig');
  }}
);

// ---- Grounded 2-Bone Analytic IK Solver ----
const L1 = 0.44, L2 = 0.39, ANKLE_REST_Y = 0.11;
const _vDiff = new THREE.Vector3(), _vDir = new THREE.Vector3(), _vPoleOrtho = new THREE.Vector3();
const _parentWQ = new THREE.Quaternion(), _targetBQ = new THREE.Quaternion(), _deltaWQ = new THREE.Quaternion();
const _footPitchQ = new THREE.Quaternion(), _axisX = new THREE.Vector3(1, 0, 0);

function solveTwoBoneIK(hipW, ankleW, poleDirW) {{
  _vDiff.subVectors(ankleW, hipW);
  const d = THREE.MathUtils.clamp(_vDiff.length(), Math.abs(L1 - L2) + 0.04, (L1 + L2) * 0.996);
  _vDir.copy(_vDiff).normalize();
  const cosA = THREE.MathUtils.clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
  const sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
  _vPoleOrtho.copy(poleDirW).addScaledVector(_vDir, -poleDirW.dot(_vDir));
  if (_vPoleOrtho.lengthSq() < 1e-6) _vPoleOrtho.set(0, 0, 1);
  _vPoleOrtho.normalize();
  return hipW.clone().addScaledVector(_vDir, L1 * cosA).addScaledVector(_vPoleOrtho, L1 * sinA);
}}
function orientBoneSegment(key, worldFrom, worldTo, frontHintW) {{
  const b = rigBones[key]; if (!b) return;
  const dirW = new THREE.Vector3().subVectors(worldTo, worldFrom).normalize();
  _targetBQ.copy(makeLegBasisQuat(dirW, frontHintW));
  _deltaWQ.copy(_targetBQ).multiply(Q_REST_DOWN_INV);
  b.parent.getWorldQuaternion(_parentWQ);
  b.quaternion.copy(_parentWQ.clone().invert().multiply(_deltaWQ).multiply(boneRestWorldQ[key]));
  b.updateWorldMatrix(true, true);
}}
function keepFootGrounded(key, pitchOffset = 0.0) {{
  const b = rigBones[key]; if (!b) return;
  b.parent.getWorldQuaternion(_parentWQ);
  _footPitchQ.setFromAxisAngle(_axisX, pitchOffset);
  b.quaternion.copy(_parentWQ.clone().invert().multiply(_footPitchQ).multiply(boneRestWorldQ[key]));
  b.updateWorldMatrix(true, true);
}}

// ---- Fluid 10-Keyframe Catmull-Rom Spline Choreography ----
const PLAYFUL_KEYS = [
  [ 0.022, -0.026, -0.044,  0.055, -0.072, 0.110, 0.000, 0.00,  0.072, 0.110, 0.015, 0.00],
  [-0.012, -0.036,  0.018, -0.020, -0.074, 0.110, 0.000, 0.00,  0.072, 0.110, 0.020, 0.02],
  [-0.028, -0.028,  0.052, -0.068, -0.070, 0.110, -0.008,0.00,  0.068, 0.118, 0.040, 0.12],
  [-0.024, -0.038,  0.048, -0.095, -0.056, 0.110, -0.015,0.00, -0.018, 0.160, 0.095, 0.38],
  [-0.022, -0.044,  0.056, -0.105, -0.052, 0.110, -0.018,0.00, -0.095, 0.128, 0.115, 0.35],
  [-0.016, -0.034,  0.038, -0.085, -0.052, 0.110, -0.018,0.00, -0.095, 0.128, 0.115, 0.34],
  [-0.026, -0.042,  0.058, -0.092, -0.055, 0.110, -0.015,0.00, -0.010, 0.155, 0.088, 0.32],
  [ 0.024, -0.030, -0.046,  0.062, -0.070, 0.110, 0.012, 0.00,  0.074, 0.110, 0.005, 0.00],
  [ 0.026, -0.042, -0.052,  0.085, -0.058, 0.126, 0.042, 0.24,  0.074, 0.110, -0.008,0.00],
  [ 0.008, -0.032, -0.016,  0.024, -0.072, 0.110, 0.004, 0.00,  0.072, 0.110, 0.012, 0.00],
];
function catmullRom(p0, p1, p2, p3, t) {{
  const t2 = t * t, t3 = t2 * t;
  return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
}}
function sampleLoopSpline(keys, normT) {{
  const n = keys.length, f = (((normT % 1) + 1) % 1) * n;
  const i1 = Math.floor(f), t = f - i1;
  const k0 = keys[(i1 - 1 + n) % n], k1 = keys[i1 % n], k2 = keys[(i1 + 1) % n], k3 = keys[(i1 + 2) % n];
  return k1.map((_, idx) => catmullRom(k0[idx], k1[idx], k2[idx], k3[idx], t));
}}

let motionMode = 'playful', animTime = 0, flinch = 0, flinchSide = 1;
const skirtSpring = {{ x: 0, vx: 0, y: 0, vy: 0 }};
let prevPelvisX = 0, prevPelvisY = 0;
const curState = {{ px: 0, py: -0.028, pRoll: 0, pYaw: 0, fRx: -0.072, fRy: ANKLE_REST_Y, fRz: 0, fRpitch: 0, fLx: 0.072, fLy: ANKLE_REST_Y, fLz: 0, fLpitch: 0 }};

function computeTarget(mode, t) {{
  if (mode === 'pause') return curState;
  if (mode === 'gentle') {{
    const s = Math.sin(t * 0.78), br = Math.sin(t * 1.45);
    return {{ px: -0.016 * s, py: -0.026 - 0.008 * Math.abs(s) + 0.003 * br, pRoll: 0.034 * s, pYaw: -0.042 * s, fRx: -0.072, fRy: ANKLE_REST_Y, fRz: 0, fRpitch: 0, fLx: 0.072, fLy: ANKLE_REST_Y, fLz: 0.016, fLpitch: 0 }};
  }}
  if (mode === 'cross') {{
    const bob = Math.sin(t * 1.6);
    return {{ px: -0.022 + 0.007 * bob, py: -0.042 + 0.006 * Math.sin(t * 3.2), pRoll: 0.052 + 0.014 * bob, pYaw: -0.10 + 0.022 * Math.sin(t * 0.85), fRx: -0.052, fRy: ANKLE_REST_Y, fRz: -0.018, fRpitch: 0, fLx: -0.095, fLy: ANKLE_REST_Y + 0.018, fLz: 0.115, fLpitch: 0.35 }};
  }}
  const vals = sampleLoopSpline(PLAYFUL_KEYS, t / 13.5);
  return {{ px: vals[0], py: vals[1] + Math.sin(t * 2.8) * 0.003, pRoll: vals[2], pYaw: vals[3], fRx: vals[4], fRy: vals[5], fRz: vals[6], fRpitch: vals[7], fLx: vals[8], fLy: vals[9], fLz: vals[10], fLpitch: vals[11] }};
}}
function triggerFlinch(side = 1) {{ flinch = 1.0; flinchSide = side; }}

const _hipRW = new THREE.Vector3(), _hipLW = new THREE.Vector3(), _ankRW = new THREE.Vector3(), _ankLW = new THREE.Vector3();
const _poleR = new THREE.Vector3(0.14, 0, 1).normalize(), _poleL = new THREE.Vector3(-0.14, 0, 1).normalize();

function updateRigAndSkirt(dt) {{
  if (!rigBones.Pelvis) return;
  if (motionMode !== 'pause') animTime += dt;
  flinch = Math.max(0, flinch - dt * 2.8);
  const fHop = flinch > 0 ? Math.sin(flinch * Math.PI) * flinch : 0;
  const tgt = computeTarget(motionMode, animTime), k = Math.min(1, dt * 6.5);
  if (motionMode !== 'pause') for (const key of Object.keys(curState)) curState[key] += (tgt[key] - curState[key]) * k;

  const pX = curState.px + fHop * flinchSide * 0.016, pY = curState.py - fHop * 0.024;
  rigBones.Pelvis.position.set(boneRestLocalP.Pelvis.x + pX, boneRestLocalP.Pelvis.y + pY, boneRestLocalP.Pelvis.z);
  const qP = new THREE.Quaternion().setFromEuler(new THREE.Euler(fHop * 0.04, curState.pYaw + fHop * flinchSide * 0.08, curState.pRoll + fHop * flinchSide * 0.05));
  rigBones.Pelvis.quaternion.copy(qP).multiply(boneRestLocalQ.Pelvis);
  rigBones.Pelvis.updateWorldMatrix(true, true);

  rigBones.ThighR.getWorldPosition(_hipRW); rigBones.ThighL.getWorldPosition(_hipLW);
  _ankRW.set(curState.fRx, curState.fRy, curState.fRz); _ankLW.set(curState.fLx, curState.fLy, curState.fLz);
  const kneeRW = solveTwoBoneIK(_hipRW, _ankRW, _poleR), kneeLW = solveTwoBoneIK(_hipLW, _ankLW, _poleL);
  orientBoneSegment('ThighR', _hipRW, kneeRW, _poleR); orientBoneSegment('ShinR', kneeRW, _ankRW, _poleR); keepFootGrounded('FootR', curState.fRpitch);
  orientBoneSegment('ThighL', _hipLW, kneeLW, _poleL); orientBoneSegment('ShinL', kneeLW, _ankLW, _poleL); keepFootGrounded('FootL', curState.fLpitch);

  const vTR = new THREE.Vector3().subVectors(kneeRW, _hipRW).normalize(), vSR = new THREE.Vector3().subVectors(_ankRW, kneeRW).normalize();
  const vTL = new THREE.Vector3().subVectors(kneeLW, _hipLW).normalize(), vSL = new THREE.Vector3().subVectors(_ankLW, kneeLW).normalize();
  if (rightLegEntry) rightLegEntry.pullUniforms.uKneeBend.value = Math.max(0, 1.0 - vTR.dot(vSR));
  if (leftLegEntry) leftLegEntry.pullUniforms.uKneeBend.value = Math.max(0, 1.0 - vTL.dot(vSL));

  const velX = (pX - prevPelvisX) / Math.max(dt, 0.008), velY = (pY - prevPelvisY) / Math.max(dt, 0.008);
  prevPelvisX = pX; prevPelvisY = pY;
  skirtSpring.vx += (72.0 * (THREE.MathUtils.clamp(-velX * 0.16, -0.025, 0.025) - skirtSpring.x) - 7.4 * skirtSpring.vx) * dt;
  skirtSpring.x += skirtSpring.vx * dt;
  skirtSpring.vy += (72.0 * (THREE.MathUtils.clamp(-velY * 0.09, -0.015, 0.015) - skirtSpring.y) - 7.4 * skirtSpring.vy) * dt;
  skirtSpring.y += skirtSpring.vy * dt;
  sharedUniforms.uSkirtSway.value.set(skirtSpring.x, skirtSpring.y, Math.abs(skirtSpring.x) * 0.35);
}}

// ---- UI Controls ----
let currentMode = 'pull', brushScale = 1.0;
const statusText = document.getElementById('status-text'), statusDot = document.getElementById('status-dot');
function setStatus(msg, color = '#5eead4') {{
  statusText.textContent = msg; statusDot.style.background = color; statusDot.style.boxShadow = `0 0 8px ${{color}}`;
}}

const modeBtns = {{ pull: document.getElementById('mode-pull'), slash: document.getElementById('mode-slash'), wet: document.getElementById('mode-wet'), orbit: document.getElementById('mode-orbit') }};
function setMode(m) {{
  currentMode = m;
  for (const [k, btn] of Object.entries(modeBtns)) {{
    btn.classList.remove('active', 'wet-active');
    if (k === m) btn.classList.add(m === 'wet' ? 'wet-active' : 'active');
  }}
  canvas.classList.toggle('slash-mode', m === 'slash');
  canvas.classList.toggle('wet-mode', m === 'wet');
  controls.mouseButtons.LEFT = (m === 'orbit') ? THREE.MOUSE.ROTATE : null;
  if (m === 'orbit') cursorRing.visible = false;
}}
setMode('pull');
modeBtns.pull.onclick = () => setMode('pull');
modeBtns.slash.onclick = () => setMode('slash');
modeBtns.wet.onclick = () => setMode('wet');
modeBtns.orbit.onclick = () => setMode('orbit');

function setMotion(m) {{
  motionMode = m;
  ['mot-playful', 'mot-cross', 'mot-gentle', 'mot-pause'].forEach(id => document.getElementById(id).classList.remove('sub-active'));
  document.getElementById(`mot-${{m}}`).classList.add('sub-active');
}}
document.getElementById('mot-playful').onclick = () => setMotion('playful');
document.getElementById('mot-cross').onclick = () => setMotion('cross');
document.getElementById('mot-gentle').onclick = () => setMotion('gentle');
document.getElementById('mot-pause').onclick = () => setMotion('pause');

document.getElementById('cam-knee').onclick = () => applyCameraPreset('knee');
document.getElementById('cam-full').onclick = () => applyCameraPreset('full');
document.getElementById('cam-34').onclick = () => applyCameraPreset('view34');

function bindSlider(id, valId, cb) {{
  const el = document.getElementById(id), valEl = document.getElementById(valId);
  el.oninput = () => {{ const v = parseFloat(el.value); valEl.textContent = v.toFixed(2); cb(v); }};
}}
bindSlider('sl-tear', 'val-tear', (v) => (sharedUniforms.uTearAmount.value = v));
bindSlider('sl-wet', 'val-wet', (v) => (sharedUniforms.uWetAmount.value = v));
bindSlider('sl-sheer', 'val-sheer', (v) => (sharedUniforms.uSheerness.value = v));
bindSlider('sl-brush', 'val-brush', (v) => (brushScale = v));

// ---- Raycasting & Interactive Pull/Paint ----
const raycaster = new THREE.Raycaster(), pointer = new THREE.Vector2();
const dragPlane = new THREE.Plane(), dragPlaneHit = new THREE.Vector3();
let activePull = null, isPainting = false, paintTick = 0;

function hitLeg(clientX, clientY) {{
  const rect = canvas.getBoundingClientRect();
  pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(legEntries.map((e) => e.skinMesh), false);
  if (!hits.length) return null;
  const h = hits[0], entry = legEntries.find((e) => e.skinMesh === h.object);
  return entry ? {{ entry, hit: h }} : null;
}}
function updateCursor(res) {{
  if (!res || currentMode === 'orbit' || activePull) {{ cursorRing.visible = false; return; }}
  cursorRing.visible = true;
  const n = res.hit.face.normal.clone().transformDirection(res.hit.object.matrixWorld).normalize();
  cursorRing.position.copy(res.hit.point).addScaledVector(n, 0.005);
  cursorRing.lookAt(res.hit.point.clone().add(n));
  cursorRing.scale.setScalar(brushScale);
  cursorRing.material.color.set(currentMode === 'wet' ? 0x82c7fa : currentMode === 'slash' ? 0xf29e9e : 0xffffff);
}}

canvas.addEventListener('pointerdown', (e) => {{
  if (e.button !== 0 || currentMode === 'orbit') return;
  const res = hitLeg(e.clientX, e.clientY);
  if (!res || !res.hit.uv) return;
  demoState.active = false;
  if (currentMode === 'pull') {{
    const {{ entry, hit }} = res, camDir = new THREE.Vector3(); camera.getWorldDirection(camDir);
    dragPlane.setFromNormalAndCoplanarPoint(camDir.clone().negate(), hit.point);
    const normalW = hit.face.normal.clone().transformDirection(hit.object.matrixWorld).normalize();
    activePull = {{ entry, uv: hit.uv.clone(), worldStart: hit.point.clone(), normalW, snapped: false }};
    entry.pullUniforms.uPullOriginW.value.copy(hit.point);
    entry.pullUniforms.uPullDeltaW.value.set(0, 0, 0);
    entry.pullUniforms.uPullRadius.value = 0.088 * brushScale;
    entry.pullUniforms.uPullActive.value = 1.0;
    entry.pullUniforms.uPullUv.value.copy(hit.uv);
    entry.pullUniforms.uPullUvDelta.value.set(0, 0);
    entry.pullUniforms.uPullStrain.value = 0;
    entry.rebound = 0;
    stylusGroup.visible = true; stylusGroup.position.copy(hit.point);
    canvas.classList.add('pulling'); cursorRing.visible = false;
    setStatus('Stretching knit… watch it strain before snapping!', '#f5c26b');
  }} else {{
    isPainting = true; paintTick = 0;
    stampSnag(res.entry, res.hit.uv, currentMode, brushScale, 0.92, currentMode === 'slash');
    if (currentMode === 'slash') triggerFlinch(res.entry === rightLegEntry ? 1 : -1);
    setStatus(currentMode === 'wet' ? 'Pouring clear clearcoat liquid…' : 'Carving jagged snag & ladder…',
      currentMode === 'wet' ? '#74c0f4' : '#ef8a8e');
  }}
}});

canvas.addEventListener('pointermove', (e) => {{
  if (activePull) {{
    const rect = canvas.getBoundingClientRect();
    pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    if (raycaster.ray.intersectPlane(dragPlane, dragPlaneHit)) {{
      const worldDelta = dragPlaneHit.clone().sub(activePull.worldStart);
      const rawLen = worldDelta.length(), clampedLen = Math.min(rawLen, 0.13);
      if (rawLen > 0.0001) worldDelta.multiplyScalar(clampedLen / rawLen);
      worldDelta.addScaledVector(activePull.normalW, Math.min(rawLen * 0.42, 0.032));
      activePull.entry.pullUniforms.uPullDeltaW.value.copy(worldDelta);
      activePull.entry.pullUniforms.uPullUvDelta.value.set(worldDelta.x * 1.1, -worldDelta.y * 0.85);
      activePull.entry.pullUniforms.uPullStrain.value = Math.min(1.0, rawLen / 0.052);
      stylusGroup.position.copy(activePull.worldStart).add(worldDelta);
      stylusGroup.scale.x = worldDelta.x < 0 ? -1 : 1;
      if (!activePull.snapped && rawLen > 0.052) {{
        activePull.snapped = true;
        stampOrganicTear(activePull.entry, activePull.uv, brushScale, 1.0, 1.04, true);
        triggerFlinch(activePull.entry === rightLegEntry ? 1 : -1);
        activePull.entry.rebound = 1.0; activePull = null; stylusGroup.visible = false; canvas.classList.remove('pulling');
        setStatus('SNAP! Curled rim, wispy fibers & clearcoat rivulets.', '#ef8a8e');
      }}
    }}
    return;
  }}
  const res = hitLeg(e.clientX, e.clientY); updateCursor(res);
  if (isPainting && res && res.hit.uv && (currentMode === 'slash' || currentMode === 'wet')) {{
    paintTick++;
    if (currentMode === 'slash') {{ stylusGroup.visible = true; stylusGroup.position.copy(res.hit.point); stylusGroup.scale.x = res.entry === rightLegEntry ? -1 : 1; }}
    stampSnag(res.entry, res.hit.uv, currentMode, brushScale, 0.88, currentMode === 'slash' && (paintTick % 26 === 0));
  }}
}});

window.addEventListener('pointerup', () => {{
  if (activePull) {{
    if (!activePull.snapped && activePull.entry.pullUniforms.uPullStrain.value > 0.50) {{
      stampOrganicTear(activePull.entry, activePull.uv, brushScale * 0.92, 0.96, 0.98, true);
      triggerFlinch(activePull.entry === rightLegEntry ? 1 : -1);
      setStatus('Tear snapped open on release!', '#ef8a8e');
    }} else if (!activePull.snapped) setStatus('Released — elastic knit snapped back intact.');
    activePull.entry.rebound = 1.0; activePull = null; stylusGroup.visible = false; canvas.classList.remove('pulling');
  }}
  if (isPainting) {{ isPainting = false; stylusGroup.visible = false; setStatus('Damage persisted — pull or drag again'); }}
}});

// ---- Automated Showcase Demo ----
const demoState = {{ active: false, start: 0, phase: 0 }};
document.getElementById('btn-reset').onclick = () => {{ demoState.active = false; resetAll(); }};

// ---- Reference Video Drawer ----
const refCard = document.getElementById('ref-card');
const refVideo = document.getElementById('ref-video');
const btnRefToggle = document.getElementById('btn-ref-toggle');
const btnRefHide = document.getElementById('btn-ref-hide');
const btnRefSize = document.getElementById('btn-ref-size');
function setRefVisible(visible) {{
  refCard.classList.toggle('hidden', !visible);
  btnRefToggle.classList.toggle('sub-active', visible);
  if (!visible) refVideo.pause();
}}
btnRefToggle.onclick = () => setRefVisible(refCard.classList.contains('hidden'));
btnRefHide.onclick = () => setRefVisible(false);
btnRefSize.onclick = () => refCard.classList.toggle('expanded');
document.getElementById('btn-demo').onclick = () => {{
  resetAll(); demoState.active = true; demoState.start = performance.now() / 1000; demoState.phase = 0;
  setStatus('Demo: stretching right knee nylon progressively…', '#f5c26b');
}};

const _kneeW = new THREE.Vector3();
function kneeWorld(boneKey, ox, oy, oz) {{
  const b = rigBones[boneKey]; if (!b) return _kneeW.set(0, 0.50, 0.04);
  b.getWorldPosition(_kneeW); _kneeW.x += ox; _kneeW.y += oy; _kneeW.z += oz; return _kneeW;
}}

function demoTick(nowSec) {{
  if (!demoState.active || !rightLegEntry || !leftLegEntry) return;
  const t = nowSec - demoState.start;
  if (t < 1.8) {{
    const p = Math.min(1, t / 1.5), ease = 1.0 - Math.pow(1.0 - p, 2.4);
    const u = rightLegEntry.pullUniforms, orig = kneeWorld('ShinR', -0.036, 0.005, 0.040);
    u.uPullOriginW.value.copy(orig); u.uPullDeltaW.value.set(-0.086 * ease, 0.012 * ease, 0.024 * ease);
    u.uPullRadius.value = 0.088; u.uPullActive.value = 1.0;
    u.uPullUv.value.set(0.99, 0.47); u.uPullUvDelta.value.set(-0.08 * ease, -0.015 * ease); u.uPullStrain.value = ease;
    stylusGroup.visible = true; stylusGroup.scale.x = -1; stylusGroup.position.copy(orig).add(u.uPullDeltaW.value);
    return;
  }}
  if (demoState.phase < 1) {{
    demoState.phase = 1; stylusGroup.visible = false;
    stampOrganicTear(rightLegEntry, {{ x: 0.99, y: 0.470 }}, 1.02, 1.05, 1.06, true);
    rightLegEntry.rebound = 1.0; triggerFlinch(1);
    setStatus('SNAP! Curled rim, wispy fibers & clearcoat rivulets', '#ef8a8e');
  }}
  if (t >= 2.35 && demoState.phase < 2) {{
    demoState.phase = 2;
    stampOrganicTear(rightLegEntry, {{ x: 0.955, y: 0.402 }}, 0.84, 1.02, 0.86, true);
    stampSnag(rightLegEntry, {{ x: 0.98, y: 0.56 }}, 'wet', 1.15, 0.98);
    stampSnag(rightLegEntry, {{ x: 0.985, y: 0.65 }}, 'wet', 1.12, 0.95);
    triggerFlinch(1);
  }}
  if (t >= 2.85 && t < 4.55) {{
    if (demoState.phase < 3) {{ demoState.phase = 3; setStatus('Demo: pulling left knee nylon…', '#f5c26b'); }}
    const p = Math.min(1, (t - 2.85) / 1.4), ease = 1.0 - Math.pow(1.0 - p, 2.4);
    const u = leftLegEntry.pullUniforms, orig = kneeWorld('ShinL', 0.036, 0.010, 0.040);
    u.uPullOriginW.value.copy(orig); u.uPullDeltaW.value.set(0.084 * ease, 0.014 * ease, 0.022 * ease);
    u.uPullRadius.value = 0.088; u.uPullActive.value = 1.0;
    u.uPullUv.value.set(0.015, 0.46); u.uPullUvDelta.value.set(0.08 * ease, -0.015 * ease); u.uPullStrain.value = ease;
    stylusGroup.visible = true; stylusGroup.scale.x = 1; stylusGroup.position.copy(orig).add(u.uPullDeltaW.value);
  }}
  if (t >= 4.55 && demoState.phase < 4) {{
    demoState.phase = 4; stylusGroup.visible = false;
    stampOrganicTear(leftLegEntry, {{ x: 0.015, y: 0.458 }}, 0.98, 1.04, 1.10, true);
    leftLegEntry.rebound = 1.0; triggerFlinch(-1);
  }}
  if (t >= 5.15 && demoState.phase < 5) {{
    demoState.phase = 5;
    stampOrganicTear(leftLegEntry, {{ x: 0.032, y: 0.592 }}, 0.80, 0.90, 1.12, true);
    triggerFlinch(-1); demoState.active = false;
    setStatus('Demo complete — grab & pull either leg yourself!');
  }}
}}

// ---- Render Loop ----
let lastTime = performance.now() / 1000;
const startTime = lastTime;
function animate() {{
  requestAnimationFrame(animate);
  const now = performance.now() / 1000;
  const dt = Math.min(0.05, now - lastTime);
  lastTime = now;
  sharedUniforms.uTime.value = now - startTime;

  updateRigAndSkirt(dt);
  demoTick(now);

  if (camTween) {{
    camTween.t = Math.min(1, camTween.t + dt * 3.0);
    const ease = 1 - Math.pow(1 - camTween.t, 3);
    camera.position.lerpVectors(camTween.startPos, camTween.endPos, ease);
    controls.target.lerpVectors(camTween.startTgt, camTween.endTgt, ease);
    if (camTween.t >= 1) camTween = null;
  }}
  for (const e of legEntries) {{
    if (e.rebound > 0.001 && (!activePull || activePull.entry !== e)) {{
      e.rebound = Math.max(0, e.rebound - dt * 5.2);
      const damp = e.rebound * Math.cos((1.0 - e.rebound) * 18.0);
      e.pullUniforms.uPullActive.value = Math.max(0, Math.abs(damp));
      e.pullUniforms.uPullStrain.value = Math.max(0, e.rebound * 0.65);
      if (e.rebound <= 0.002) {{
        e.pullUniforms.uPullActive.value = 0; e.pullUniforms.uPullStrain.value = 0;
        e.pullUniforms.uPullDeltaW.value.set(0, 0, 0); e.pullUniforms.uPullUvDelta.value.set(0, 0);
      }}
    }}
  }}
  controls.update();
  renderer.render(scene, camera);
}}
animate();

window.addEventListener('resize', () => {{
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
}});
</script>
</body>
</html>
"""

HTML_PATH.write_text(html, encoding="utf-8")
INDEX_PATH.write_text(html, encoding="utf-8")
print(f"Wrote {HTML_PATH} ({HTML_PATH.stat().st_size:,} bytes)")
print(f"Wrote {INDEX_PATH} ({INDEX_PATH.stat().st_size:,} bytes)")
