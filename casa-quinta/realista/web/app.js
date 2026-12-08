// Visor de la casa con luz horneada en Cycles (sol, cielo, rebotes y lámparas).
// La geometría y los materiales vienen de casa.glb (Blender); la luz de cada superficie, de los
// mapas de luz de día y de noche. Así se ve como un render, pero se mueve a 60 fps: el navegador
// solo multiplica textura por luz, sin calcular sombras ni luces en tiempo real.
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

const $ = (id) => document.getElementById(id);
const dato = (id) => $(id).textContent.trim();

// ===================================================================== datos del plano
const T = 0.15, H = 2.70, PUERTA_ALTO = 2.10, SEP = 15.5;
const PB = {
  clave: "pb", nombre: "PLANTA BAJA", nivel: "N.P.T. ±0,00",
  cuartos: [
    { n: "Estar - Comedor", x: 0, y: 0, w: 7.90, l: 4.65, dx: -1.6, dy: -1.0 },
    { n: "Estar", x: 0, y: 4.65, w: 6.20, l: 1.50, dx: 1.2 },
    { n: "Quincho", x: 7.90, y: 0, w: 3.95, l: 2.70, dx: -0.6 },
    { n: "Escalera", x: 7.90, y: 2.70, w: 3.95, l: 1.95, dx: 0.6 },
    { n: "Baño 1", x: 6.20, y: 4.65, w: 2.30, l: 1.50, dx: 0.35 },
    { n: "Lav.", x: 8.50, y: 4.65, w: 1.05, l: 1.50, dy: -0.35 },
    { n: "Baño 2", x: 9.55, y: 4.65, w: 2.30, l: 1.50, dx: -0.35 },
  ],
  puertas: [
    { x: 1.975, y: 0, m: "h", w: 3.60, vano: true },
    { x: 5.925, y: 0, m: "h", w: 3.60, vano: true },
    { x: 9.875, y: 0, m: "h", w: 3.60, vano: true },
    { x: 3.10, y: 4.65, m: "h", w: 6.00, vano: true },
    { x: 7.90, y: 1.35, m: "v", w: 2.40, vano: true },
    { x: 7.90, y: 3.675, m: "v", w: 1.60, vano: true },
    { x: 9.025, y: 4.65, m: "h", w: 0.90, vano: true },
    { x: 7.40, y: 4.65, m: "h", w: 0.70, abre: "+", bis: "fin" },
    { x: 9.95, y: 4.65, m: "h", w: 0.70, abre: "+", bis: "inicio" },
  ],
  ventanas: [],
};
const PA = {
  clave: "pa", nombre: "PLANTA ALTA", nivel: "N.P.T. +3,00",
  cuartos: [
    { n: "Balcón", x: 0, y: 0, w: 3.98, l: 1.15, ext: true, dx: 0.9 },
    { n: "Circulación", x: 0, y: 1.15, w: 3.98, l: 2.00 },
    { n: "Sala", x: 3.98, y: 0, w: 3.93, l: 3.15, dy: -0.5 },
    { n: "Balcón", x: 7.91, y: 0, w: 3.94, l: 1.15, ext: true, dx: 0.9 },
    { n: "Mini cocina", x: 7.91, y: 1.15, w: 3.94, l: 1.55, dx: -0.4, dy: 0.1 },
    { n: "Acceso P.A.", x: 7.91, y: 2.70, w: 3.94, l: 1.95, dx: 0.6 },
    { n: "Dormitorio", x: 0, y: 3.15, w: 3.98, l: 3.00, dx: 0.9 },
    { n: "Suite", x: 3.98, y: 3.15, w: 3.93, l: 3.00, dx: 0.9 },
    { n: "Baño", x: 7.91, y: 4.65, w: 3.94, l: 1.50, dx: -0.1, dy: -0.2 },
  ],
  puertas: [
    { x: 3.98, y: 2.15, m: "v", w: 1.80, vano: true },
    { x: 7.91, y: 1.925, m: "v", w: 1.20, vano: true },
    { x: 8.60, y: 2.70, m: "h", w: 1.20, vano: true },
    { x: 3.40, y: 3.15, m: "h", w: 0.80, abre: "+", bis: "fin" },
    { x: 7.91, y: 3.60, m: "v", w: 0.80, abre: "-", bis: "inicio" },
    { x: 8.50, y: 4.65, m: "h", w: 0.70, abre: "+", bis: "inicio" },
  ],
  ventanas: [
    { x: 5.945, y: 0, m: "h", w: 3.00, alto: 2.00, ante: 0.60 },
    { x: 1.99, y: 1.15, m: "h", w: 1.60, alto: 2.10, ante: 0.00 },
    { x: 8.80, y: 1.15, m: "h", w: 1.40, alto: 2.10, ante: 0.00 },
  ],
};
const MUEBLES = JSON.parse(dato("muebles-datos"));
const ESC = JSON.parse(dato("escalas-datos"));

// ---------------------------------------------------------------- obstáculos para caminar
// Rectángulos del plano que no se pueden atravesar: muros (y antepechos bajos), hojas de puerta y muebles.
const OBST = { pb: [], pa: [] }, LIMITE = {};
const bloquea = (clave, x0, y0, x1, y1) => OBST[clave].push([Math.min(x0, x1), Math.min(y0, y1), Math.max(x0, x1), Math.max(y0, y1)]);
function obstaculos(plan) {
  const lineas = { h: new Map(), v: new Map() };
  const add = (m, k, a, b) => { const key = k.toFixed(3); if (!lineas[m].has(key)) lineas[m].set(key, []); lineas[m].get(key).push([a, b]); };
  for (const c of plan.cuartos.filter((c) => !c.ext)) {
    add("h", c.y, c.x, c.x + c.w); add("h", c.y + c.l, c.x, c.x + c.w);
    add("v", c.x, c.y, c.y + c.l); add("v", c.x + c.w, c.y, c.y + c.l);
  }
  const aberturas = plan.puertas.map((p) => ({ ...p, kind: p.vano ? "vano" : "puerta" }))
    .concat(plan.ventanas.map((v) => ({ ...v, kind: "ventana" })));
  const pared = (m, k, s, e) => { if (e - s < 1e-3) return; if (m === "h") bloquea(plan.clave, s, k - T / 2, e, k + T / 2); else bloquea(plan.clave, k - T / 2, s, k + T / 2, e); };
  for (const m of ["h", "v"]) {
    for (const [key, ivs] of lineas[m]) {
      const k = parseFloat(key);
      ivs.sort((p, q) => p[0] - q[0]);
      const unidos = [];
      for (const iv of ivs) { const u = unidos[unidos.length - 1]; if (u && iv[0] <= u[1] + 1e-6) u[1] = Math.max(u[1], iv[1]); else unidos.push([...iv]); }
      for (const [a, b] of unidos) {
        const ops = aberturas.filter((o) => o.m === m && Math.abs((m === "h" ? o.y : o.x) - k) < 0.01)
          .map((o) => { const c = m === "h" ? o.x : o.y; return { ...o, a: c - o.w / 2, b: c + o.w / 2 }; })
          .filter((o) => o.b > a && o.a < b).sort((p, q) => p.a - q.a);
        let cur = a - T / 2;
        for (const o of ops) {
          pared(m, k, cur, o.a);
          if (o.kind === "ventana" && o.ante < 1.0) pared(m, k, o.a, o.b);
          if (o.kind === "puerta") hojaAbierta(plan.clave, o);
          cur = o.b;
        }
        pared(m, k, cur, b + T / 2);
      }
    }
  }
  for (const p of MUEBLES.filter((m) => m.p === plan.clave)) if (p.obs !== false) bloquea(plan.clave, p.x0, p.y0, p.x1, p.y1);
  const xs = plan.cuartos.flatMap((c) => [c.x, c.x + c.w]), ys = plan.cuartos.flatMap((c) => [c.y, c.y + c.l]);
  const x0 = Math.min(...xs) - T / 2, x1 = Math.max(...xs) + T / 2, y0 = Math.min(...ys) - T / 2, y1 = Math.max(...ys) + T / 2;
  LIMITE[plan.clave] = [x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5];
  return { cx: (x0 + x1) / 2, cz: -(y0 + y1) / 2, y0 };
}
// hoja de puerta abierta 90° (igual que en el modelo de Blender)
function hojaAbierta(clave, p) {
  const s = p.abre === "-" ? -1 : 1, fin = p.bis === "fin";
  if (p.m === "h") { const hx = fin ? p.x + p.w / 2 - 0.02 : p.x - p.w / 2 + 0.02; bloquea(clave, hx - 0.03, p.y + s * T / 2, hx + 0.03, p.y + s * (T / 2 + p.w)); }
  else { const hy = fin ? p.y + p.w / 2 - 0.02 : p.y - p.w / 2 + 0.02; bloquea(clave, p.x + s * T / 2, hy - 0.03, p.x + s * (T / 2 + p.w), hy + 0.03); }
}

// ===================================================================== renderer y escena
const params = new URLSearchParams(location.search);
const PR_FIJO = params.has("pr") ? parseFloat(params.get("pr")) : null;
let pr = PR_FIJO ?? Math.min(window.devicePixelRatio || 1, 1.5);
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(pr);
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.AgXToneMapping;       // la misma curva de color que el render de Blender
renderer.toneMappingExposure = 1.0;
$("app").appendChild(renderer.domElement);
const ANISO = Math.min(8, renderer.capabilities.getMaxAnisotropy());

const scene = new THREE.Scene();
const HORIZONTE = [new THREE.Color(0xdfe3e1), new THREE.Color(0x141a27)];
const CENIT = [new THREE.Color(0x7fa6cf), new THREE.Color(0x05070d)];
scene.fog = new THREE.Fog(HORIZONTE[0].clone(), 60, 190);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(renderer), 0.04).texture;   // solo reflejos

// cielo: degradado del horizonte al cenit
const uCielo = { horizonte: { value: HORIZONTE[0].clone() }, cenit: { value: CENIT[0].clone() } };
const cielo = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 16), new THREE.ShaderMaterial({
  uniforms: uCielo, side: THREE.BackSide, depthWrite: false, fog: false,
  vertexShader: "varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: "uniform vec3 horizonte, cenit; varying vec3 vP; void main(){ float h = clamp(normalize(vP).y, 0.0, 1.0); gl_FragColor = vec4(mix(horizonte, cenit, pow(h, 0.55)), 1.0); }",
}));
cielo.renderOrder = -1; scene.add(cielo);

const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.05, 600);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

// ===================================================================== luz horneada
// Cada material lee dos mapas de luz (día y noche) por su segunda UV y los mezcla. La luz difusa del
// entorno se quita: ya está en el mapa. El entorno solo aporta los reflejos (metal, loza, laca).
const MEZCLA = { value: 0 };
const TROZO = THREE.ShaderChunk.lights_fragment_maps
  .replace("vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );",
    "vec4 lightMapTexel = mix( texture2D( lightMap, vLightMapUv ) * lmEscA, texture2D( lightMapB, vLightMapUv ) * lmEscB, lmMezcla );")
  .replace("iblIrradiance += getIBLIrradiance( geometryNormal );", "");
if (!TROZO.includes("lightMapB") || TROZO.includes("getIBLIrradiance( geometryNormal )")) console.warn("shader de luz horneada sin aplicar");
const MATS = [];
const MATE = /^(cesped|pared|cielo|lino|tela_|algodon|yute|lana_|ladrillo|concreto|pantalla|piso_balcon)/;
function horneado(mat, lm) {
  const m = mat.clone();
  m.lightMap = lm.dia; m.lightMapIntensity = 1;
  const u = { lightMapB: { value: lm.noche }, lmEscA: { value: Math.PI * lm.escDia }, lmEscB: { value: Math.PI * lm.escNoche }, lmMezcla: MEZCLA };
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.fragmentShader = sh.fragmentShader
      .replace("void main() {", "uniform sampler2D lightMapB;\nuniform float lmEscA, lmEscB, lmMezcla;\nvoid main() {")
      .replace("#include <lights_fragment_maps>", TROZO);
  };
  m.customProgramCacheKey = () => "horneado";
  // reflejos del entorno: plenos en metales, suaves en laca y loza, ninguno en lo mate (pasto, tela, revoque)
  m.userData.env = m.metalness > 0.5 ? 1.0 : MATE.test(m.name) || (m.roughness >= 0.8 && !m.roughnessMap) ? 0 : 0.3;
  for (const k of ["map", "normalMap", "roughnessMap", "metalnessMap"]) if (m[k]) m[k].anisotropy = ANISO;
  MATS.push(m);
  return m;
}
const matVidrio = new THREE.MeshPhysicalMaterial({ color: 0xe8f0f0, roughness: 0.03, metalness: 0, transparent: true, opacity: 0.1, envMapIntensity: 1.2, depthWrite: false });
const BRILLAN = /pantalla|ceiling_lamp_01_glass|ceiling_globe/;     // pantallas que se encienden de noche
const encendibles = [];

async function base64(id) {
  const s = dato(id);
  try { return await (await fetch("data:application/octet-stream;base64," + s)).arrayBuffer(); }
  catch { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a.buffer; }
}
async function mapa(id) {
  const t = await new THREE.TextureLoader().loadAsync("data:image/jpeg;base64," + dato(id));
  t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.channel = 1;
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = ANISO;
  return t;
}

const pb = { g: new THREE.Group(), etq: new THREE.Group() }, pa = { g: new THREE.Group(), etq: new THREE.Group() };
Object.assign(pb, obstaculos(PB)); Object.assign(pa, obstaculos(PA));
pb.g.add(pb.etq); pa.g.add(pa.etq); scene.add(pb.g, pa.g);
const exterior = new THREE.Group(); scene.add(exterior);

async function cargar() {
  const [buf, ...lms] = await Promise.all([base64("glb"), ...["PB_dia", "PB_noche", "PA_dia", "PA_noche", "EXT_dia", "EXT_noche"].map((k) => mapa("lm-" + k))]);
  const LM = {};
  ["PB", "PA", "EXT"].forEach((g, i) => { LM[g] = { dia: lms[2 * i], noche: lms[2 * i + 1], escDia: ESC[g + "_dia"], escNoche: ESC[g + "_noche"] }; });
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buf, "");
  const raices = [...gltf.scene.children];
  for (const r of raices) {
    const g = r.name.slice(0, r.name.indexOf("_"));
    const destino = g === "PB" ? pb.g : g === "PA" ? pa.g : exterior;
    r.traverse((o) => {
      if (!o.isMesh) return;
      o.updateMatrix(); o.matrixAutoUpdate = false;     // la casa no se mueve (la matriz guarda la descuantización)
      if (/VIDRIO/.test(r.name) || o.material.name === "vidrio") { o.material = matVidrio; o.renderOrder = 2; return; }
      if (!o.geometry.attributes.uv1) return;
      o.material = horneado(o.material, LM[g]);
      if (BRILLAN.test(o.material.name)) { o.material.emissive = new THREE.Color(0xffc48a); o.material.emissiveIntensity = 0; encendibles.push(o.material); }
    });
    destino.add(r);
  }
  // pasto más allá del terreno horneado: mismo pasto, con la luz media del sol (o de la noche)
  const cesped = MATS.find((m) => m.name === "cesped");
  if (cesped) {
    const t = cesped.map.clone(); t.repeat.set(500 / 2.5, 500 / 2.5); t.offset.set(0, 0); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true;
    const lejos = new THREE.Mesh(new THREE.PlaneGeometry(500, 500), new THREE.MeshBasicMaterial({ map: t, polygonOffset: true, polygonOffsetFactor: 4, polygonOffsetUnits: 4 }));
    lejos.rotation.x = -Math.PI / 2; lejos.position.y = -0.224; lejos.renderOrder = -0.5;
    const rgb = (v, d) => new THREE.Color().setRGB(...(Array.isArray(v) ? v : [v ?? d, v ?? d, v ?? d]));
    lejos.userData.luz = [rgb(ESC.EXT_dia_medio, 1), rgb(ESC.EXT_noche_medio, 0.002)];
    exterior.add(lejos); fondoPasto = lejos;
  }
}
let fondoPasto = null;

// ---------------------------------------------------------------- etiquetas
function etiqueta(texto1, texto2, ancho = 2.4) {
  const cv = document.createElement("canvas"); cv.width = 512; cv.height = 200;
  const ctx = cv.getContext("2d");
  ctx.fillStyle = "rgba(255,255,255,0.92)";
  ctx.beginPath(); ctx.roundRect(4, 4, 504, 192, 26); ctx.fill();
  ctx.fillStyle = "#1f2326"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.font = "bold 58px Calibri, Arial, sans-serif"; ctx.fillText(texto1, 256, 70);
  ctx.fillStyle = "#4a5a61"; ctx.font = "40px Calibri, Arial, sans-serif"; ctx.fillText(texto2, 256, 145);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true, toneMapped: false, fog: false }));
  sp.scale.set(ancho, ancho * 200 / 512, 1); sp.renderOrder = 10;
  return sp;
}
const fmt = (n, d = 2) => n.toLocaleString("es-PY", { minimumFractionDigits: d, maximumFractionDigits: d });
for (const [plan, p, off] of [[PB, pb, 0], [PA, pa, SEP]]) {
  for (const c of plan.cuartos) {
    const a = c.ext ? c.w * c.l : (c.w - T) * (c.l - T);
    const sp = etiqueta(c.n, `${fmt(a)} m² · ${fmt(a * 10.7639, 1)} ft²`, c.w < 2 ? 1.15 : 1.9);
    sp.position.set(c.x + c.w / 2 + (c.dx || 0) + off, 3.2, -(c.y + c.l / 2 + (c.dy || 0)));
    p.etq.add(sp);
  }
  const t = etiqueta(plan.nombre, plan.nivel, 3.6);
  t.position.set(p.cx + off, 0.4, -p.y0 + 1.6); p.etq.add(t);
}

// ===================================================================== día y noche
let noche = 0, nocheObj = 0;
const lerp = (a, b, k) => a + (b - a) * k;
const EXPO = [1.0, parseFloat(ESC.exposicion_noche ?? 1.6)];
function aplicarLuz(k) {
  MEZCLA.value = k;
  uCielo.horizonte.value.lerpColors(HORIZONTE[0], HORIZONTE[1], k);
  uCielo.cenit.value.lerpColors(CENIT[0], CENIT[1], k);
  scene.fog.color.copy(uCielo.horizonte.value);
  renderer.toneMappingExposure = lerp(EXPO[0], EXPO[1], k);
  for (const m of MATS) m.envMapIntensity = m.userData.env * lerp(1, 0.08, k);
  for (const m of encendibles) m.emissiveIntensity = lerp(0, 2.5, k);
  if (fondoPasto) { const [d, n] = fondoPasto.userData.luz; fondoPasto.material.color.lerpColors(d, n, k); }
}

// ===================================================================== cámara: vistas, viaje inicial
const V = (x, y, z) => new THREE.Vector3(x, y, z);
function aerea(t, d) { return { pos: V(t.x, d * 0.92, t.z + d * 0.42), tgt: t, fov: 40 }; }
const VISTAS = {
  ambas: () => aerea(V((pb.cx + pa.cx + SEP) / 2 - 1.2, 0, pb.cz + 0.6), 30),
  pb: () => aerea(V(pb.cx, 0, pb.cz), 15),
  pa: () => aerea(V(pa.cx + SEP, 0, pa.cz), 15),
  interior: () => ({ pos: V(7.35, 1.55, -3.35), tgt: V(2.2, 0.8, -2.5), fov: 60 }),
};
let modo = "ambas", tween = null, etqOn = true;
const easing = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
function limites(nombre) {
  if (nombre === "interior") Object.assign(controls, { minDistance: 0.6, maxDistance: 5.5, minPolarAngle: 0.5, maxPolarAngle: 1.62, panSpeed: 0.6 });
  else Object.assign(controls, { minDistance: 3, maxDistance: 80, minPolarAngle: 0, maxPolarAngle: Math.PI / 2 - 0.05, panSpeed: 1 });
}
function visibilidad() {
  const dentro = modo === "recorrer" || modo === "visita";
  pb.g.visible = dentro ? plantaActiva === "pb" : modo !== "pa";
  pa.g.visible = dentro ? plantaActiva === "pa" : modo === "ambas" || modo === "pa";
  for (const p of [pb, pa]) p.etq.visible = etqOn && modo !== "interior" && !dentro;
  if (!dentro) letrero(null);
}
function viaje(nombre, dur = 2.0) {
  const desdeDentro = modo === "recorrer" || modo === "visita";
  if (desdeDentro) {
    controls.target.copy(camera.position).addScaledVector(camera.getWorldDirection(new THREE.Vector3()), 2);
    paseo = null; visita = null; letrero(null); elFundido.style.opacity = "0";
  }
  const d = VISTAS[nombre]();
  const p0 = camera.position.clone(), p1 = d.pos;
  let c1 = p0.clone().lerp(p1, 1 / 3), c2 = p0.clone().lerp(p1, 2 / 3);
  if (nombre === "interior") { c1 = V(lerp(p0.x, p1.x, 0.5), p0.y * 0.55, p0.z + 2); c2 = V(p1.x - 0.4, p1.y + 0.5, p1.z + 5.5); }
  else if (desdeDentro) { c1 = p0.clone().add(V(0, 4, 0)); c2 = p1.clone().lerp(p0, 0.3).add(V(0, 3, 0)); }
  else if (modo === "interior") { c1 = V(p0.x - 0.4, p0.y + 0.5, p0.z + 5.5); c2 = V(lerp(p0.x, p1.x, 0.5), p1.y * 0.55, p1.z + 2); }
  const previo = modo;
  modo = nombre; marcar(nombre);
  pb.g.visible = true; if (nombre === "ambas" || nombre === "pa" || previo === "ambas" || previo === "pa" || desdeDentro) pa.g.visible = true;
  for (const p of [pb, pa]) p.etq.visible = etqOn && nombre !== "interior";
  controls.enabled = false;
  tween = { u: 0, dur, p0, c1, c2, p1, t0: controls.target.clone(), t1: d.tgt, f0: camera.fov, f1: d.fov,
    fin() { controls.enabled = true; limites(nombre); visibilidad(); } };
}
function avanzar(dt) {
  if (!tween) return;
  tween.u = Math.min(1, tween.u + dt / tween.dur);
  const e = easing(tween.u), s = 1 - e;
  camera.position.set(0, 0, 0).addScaledVector(tween.p0, s * s * s).addScaledVector(tween.c1, 3 * s * s * e)
    .addScaledVector(tween.c2, 3 * s * e * e).addScaledVector(tween.p1, e * e * e);
  controls.target.lerpVectors(tween.t0, tween.t1, e);
  camera.fov = lerp(tween.f0, tween.f1, e); camera.updateProjectionMatrix();
  camera.lookAt(controls.target);
  if (tween.u >= 1) { const t = tween; tween = null; t.fin(); }
}
let intro = null;
const elegir = (n) => () => { clearTimeout(intro); if (modo === "recorrer" && (n === "pb" || n === "pa")) recorrer(n); else viaje(n); };
for (const n of ["ambas", "pb", "pa", "interior"]) $("b-" + n).onclick = elegir(n);
renderer.domElement.addEventListener("pointerdown", () => { if (tween) tween.u = 1 - 1e-6; });

// ===================================================================== recorrer y visita guiada
const OJOS = 1.6, RADIO = 0.22;
const OFF = { pb: 0, pa: SEP };
const PLANES = { pb: PB, pa: PA };
const choca = (clave, x, y, r = RADIO) => {
  const L = LIMITE[clave];
  if (x < L[0] || y < L[1] || x > L[2] || y > L[3]) return true;
  for (const [a, b, c, d] of OBST[clave]) { const dx = Math.max(a - x, 0, x - c), dy = Math.max(b - y, 0, y - d); if (dx * dx + dy * dy < r * r) return true; }
  return false;
};
const nombreEn = (clave, x, y) => { const c = PLANES[clave].cuartos.find((q) => x > q.x && x < q.x + q.w && y > q.y && y < q.y + q.l); return c ? c.n : "Exterior"; };
const elLetrero = $("letrero"), elTexto = $("letrero-texto"), elAyuda = $("letrero-ayuda"), elFundido = $("fundido");
function letrero(texto, ayuda = "") {
  if (texto === null) { elLetrero.classList.remove("ver"); return; }
  if (elTexto.textContent !== texto) elTexto.textContent = texto;
  if (elAyuda.textContent !== ayuda) elAyuda.textContent = ayuda;
  elLetrero.classList.add("ver");
}
let plantaActiva = "pb", paseo = null, visita = null, fundido = 0, finVisita = 0;
const teclas = new Set();
const AYUDA = "Flechas o W A S D: caminar · arrastrar el ratón: mirar · Mayús: más rápido";
const INICIO = { pb: { x: 4.1, y: 0.8, yaw: 0.35, pitch: -0.1 }, pa: { x: 10.6, y: 3.7, yaw: Math.PI / 2, pitch: -0.08 } };
function marcar(nombre) { for (const id of ["ambas", "pb", "pa", "interior", "recorrer", "visita"]) $("b-" + id).classList.toggle("on", id === nombre); }
function poseActual() {
  const d = camera.getWorldDirection(new THREE.Vector3());
  return { x: camera.position.x - OFF[plantaActiva], y: -camera.position.z, yaw: Math.atan2(-d.x, -d.z), pitch: Math.asin(THREE.MathUtils.clamp(d.y, -1, 1)) };
}
function recorrer(clave = modo === "pa" ? "pa" : "pb", pose = null, suave = true) {
  clearTimeout(intro); tween = null; visita = null;
  if (suave) fundido = 1;
  const P = pose || INICIO[clave];
  plantaActiva = clave;
  paseo = { x: P.x, y: P.y, yaw: P.yaw, pitch: Math.max(-1.2, Math.min(1.2, P.pitch)) };
  modo = "recorrer"; marcar("recorrer");
  controls.enabled = false;
  camera.fov = 70; camera.updateProjectionMatrix();
  visibilidad(); aplicarPaseo();
}
function aplicarPaseo() { camera.position.set(paseo.x + OFF[plantaActiva], OJOS, -paseo.y); camera.rotation.set(paseo.pitch, paseo.yaw, 0, "YXZ"); }
function caminar(dt) {
  let f = 0, s = 0;
  if (teclas.has("ArrowUp") || teclas.has("KeyW")) f += 1;
  if (teclas.has("ArrowDown") || teclas.has("KeyS")) f -= 1;
  if (teclas.has("ArrowRight") || teclas.has("KeyD")) s += 1;
  if (teclas.has("ArrowLeft") || teclas.has("KeyA")) s -= 1;
  if (f || s) {
    const v = (teclas.has("ShiftLeft") || teclas.has("ShiftRight") ? 2.6 : 1.3) * dt / Math.hypot(f, s);
    const sy = Math.sin(paseo.yaw), cy = Math.cos(paseo.yaw);
    const dx = (-sy * f + cy * s) * v, dy = (cy * f + sy * s) * v;
    if (!choca(plantaActiva, paseo.x + dx, paseo.y)) paseo.x += dx;      // se desliza junto a paredes y muebles
    if (!choca(plantaActiva, paseo.x, paseo.y + dy)) paseo.y += dy;
  }
  aplicarPaseo();
  const aqui = nombreEn(plantaActiva, paseo.x, paseo.y);
  letrero(performance.now() < finVisita ? `Fin de la visita · ${aqui}` : aqui, AYUDA);
}
let arrastre = null;
renderer.domElement.addEventListener("pointerdown", (e) => {
  if (modo === "visita") recorrer(plantaActiva, poseActual(), false);
  if (modo === "recorrer") { arrastre = { x: e.clientX, y: e.clientY }; renderer.domElement.setPointerCapture(e.pointerId); }
});
renderer.domElement.addEventListener("pointermove", (e) => {
  if (!arrastre || modo !== "recorrer") return;
  paseo.yaw += (e.clientX - arrastre.x) * 0.0045;
  paseo.pitch = Math.max(-1.2, Math.min(1.2, paseo.pitch + (e.clientY - arrastre.y) * 0.0045));
  arrastre = { x: e.clientX, y: e.clientY };
});
renderer.domElement.addEventListener("pointerup", () => { arrastre = null; });
const MOVER = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "KeyW", "KeyA", "KeyS", "KeyD", "ShiftLeft", "ShiftRight"];
window.addEventListener("keydown", (e) => {
  if (!MOVER.includes(e.code)) return;
  if (modo === "visita" && !e.code.startsWith("Shift")) recorrer(plantaActiva, poseActual(), false);
  if (modo === "recorrer") { teclas.add(e.code); e.preventDefault(); }
});
window.addEventListener("keyup", (e) => teclas.delete(e.code));
window.addEventListener("blur", () => teclas.clear());

// visita guiada: 30 s. Puntos [x, y, mirar x, mirar y, altura de la mirada, segundo, nombre]
const RUTA_PB = [
  [5.9, -1.45, 5.0, 2.0, 1.2, 0.0, "Acceso principal"],
  [5.6, -0.3, 3.0, 2.4, 1.0, 1.8, "Estar - Comedor"],
  [4.2, 1.6, 1.5, 2.6, 0.8, 3.6, null],
  [4.0, 3.9, 1.8, 5.7, 1.0, 5.4, "Estar"],
  [7.35, 3.8, 6.9, 5.6, 0.8, 7.2, "Baño 1"],
  [8.6, 3.7, 10.5, 3.6, 1.5, 8.6, "Escalera"],
  [9.6, 3.9, 9.1, 5.8, 1.0, 10.0, "Lavamanos y Baño 2"],
  [7.4, 3.4, 8.0, 1.6, 1.0, 11.0, null],
  [7.35, 2.2, 9.5, 1.4, 1.0, 11.8, null],
  [8.9, 1.3, 10.6, 2.2, 1.0, 12.8, "Quincho · cocina"],
  [10.0, 1.0, 11.3, 0.9, 1.1, 14.2, null],
];
const RUTA_PA = [
  [10.9, 3.9, 8.6, 3.4, 1.3, 15.2, "Acceso planta alta"],
  [8.6, 3.9, 8.6, 5.7, 1.0, 16.6, "Baño"],
  [8.4, 3.6, 6.0, 3.9, 0.9, 18.0, "Suite"],
  [6.7, 3.55, 5.0, 4.8, 0.7, 19.3, null],
  [7.75, 3.6, 8.9, 2.9, 1.1, 20.0, "Acceso planta alta"],
  [8.6, 3.3, 8.6, 1.6, 1.0, 20.8, "Mini cocina"],
  [9.0, 2.0, 11.3, 1.9, 1.0, 22.0, null],
  [8.9, 1.8, 9.3, 0.4, 0.8, 23.2, "Balcón"],
  [7.2, 1.9, 5.0, 1.4, 0.7, 24.4, "Sala"],
  [6.85, 1.05, 5.5, 1.9, 0.7, 24.95, null],
  [5.95, 0.95, 5.9, 2.8, 0.7, 25.5, null],
  [4.4, 1.7, 2.0, 1.5, 1.0, 26.3, null],
  [3.2, 2.2, 1.9, 0.5, 1.1, 27.1, "Circulación"],
  [3.4, 2.6, 3.4, 4.5, 1.0, 28.0, "Dormitorio"],
  [2.7, 4.3, 0.9, 4.6, 0.6, 29.2, null],
  [2.6, 4.6, 0.6, 5.6, 0.7, 30.0, null],
];
const DURACION = 30, CAMBIO = 14.7;
function tramoRuta(ruta, clave) {
  const off = OFF[clave];
  return { ruta, clave,
    pos: new THREE.CatmullRomCurve3(ruta.map((p) => V(p[0] + off, OJOS, -p[1])), false, "centripetal"),
    mira: new THREE.CatmullRomCurve3(ruta.map((p) => V(p[2] + off, p[4], -p[3])), false, "centripetal") };
}
const TRAMOS = [tramoRuta(RUTA_PB, "pb"), tramoRuta(RUTA_PA, "pa")];
function enRuta(tr, t) {
  const r = tr.ruta, n = r.length;
  t = Math.max(r[0][5], Math.min(r[n - 1][5], t));
  let i = 0; while (i < n - 2 && t >= r[i + 1][5]) i++;
  const fr = (t - r[i][5]) / (r[i + 1][5] - r[i][5]), u = (i + fr) / (n - 1);
  let j = fr > 0.5 ? i + 1 : i; while (j > 0 && !r[j][6]) j--;
  return { pos: tr.pos.getPoint(u), mira: tr.mira.getPoint(u), nombre: r[j][6] };
}
function visitaGuiada() {
  clearTimeout(intro); tween = null; paseo = null;
  visita = { t: 0 }; modo = "visita"; marcar("visita");
  controls.enabled = false; camera.fov = 65; camera.updateProjectionMatrix();
  plantaActiva = "pb"; visibilidad();
}
function guiar(dt) {
  visita.t += dt;
  const t = visita.t, clave = t < CAMBIO ? "pb" : "pa";
  if (clave !== plantaActiva) { plantaActiva = clave; visibilidad(); }
  const p = enRuta(TRAMOS[clave === "pb" ? 0 : 1], t);
  camera.position.copy(p.pos); camera.lookAt(p.mira);
  elFundido.style.opacity = String(Math.max(fundido, t < 0.6 ? 1 - t / 0.6 : 0, Math.max(0, 1 - Math.abs(t - CAMBIO) / 0.6)));
  const subiendo = Math.abs(t - CAMBIO) < 0.6;
  letrero(subiendo ? "Subiendo a la planta alta" : p.nombre, window.__video ? "" : `Visita guiada · ${Math.min(DURACION, Math.ceil(t))} / ${DURACION} s`);
  if (t >= DURACION) { recorrer("pa", poseActual(), false); finVisita = performance.now() + 4000; }
}
$("b-recorrer").onclick = () => recorrer(modo === "recorrer" ? plantaActiva : modo === "pa" ? "pa" : "pb");
$("b-visita").onclick = () => visitaGuiada();
const bNoche = $("b-noche");
bNoche.onclick = () => {
  nocheObj = nocheObj ? 0 : 1;
  bNoche.textContent = nocheObj ? "Día" : "Noche";
  bNoche.setAttribute("aria-pressed", String(!!nocheObj)); bNoche.classList.toggle("on", !!nocheObj);
};
const bEtq = $("b-etq");
bEtq.onclick = () => { etqOn = !etqOn; bEtq.classList.toggle("on", etqOn); bEtq.setAttribute("aria-pressed", etqOn); visibilidad(); };

{ const d = VISTAS.ambas(); camera.position.copy(d.pos); controls.target.copy(d.tgt); camera.fov = d.fov; camera.updateProjectionMatrix(); limites("ambas"); visibilidad(); }
window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight; camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// ===================================================================== bucle a 60 fps
const reloj = new THREE.Clock(), fpsEl = $("fps");
let acc = 0, cuadros = 0, lentos = 0;
function bucle(dtFijo) {
  const dt = typeof dtFijo === "number" ? dtFijo : Math.min(reloj.getDelta(), 0.1);
  avanzar(dt);
  if (modo === "recorrer" && paseo) caminar(dt);
  else if (modo === "visita" && visita) guiar(dt);
  if (fundido > 0) { fundido = Math.max(0, fundido - dt * 2.5); if (modo !== "visita") elFundido.style.opacity = String(fundido); }
  if (noche !== nocheObj) { noche = nocheObj > noche ? Math.min(1, noche + dt / 1.5) : Math.max(0, noche - dt / 1.5); aplicarLuz(easing(noche)); }
  if (!tween && controls.enabled) controls.update();
  cielo.position.copy(camera.position);
  renderer.render(scene, camera);
  acc += dt; cuadros++;
  if (acc >= 1) {
    const fps = cuadros / acc;
    fpsEl.textContent = `${Math.round(fps)} fps · ${renderer.info.render.calls} llamadas · resolución ${pr.toFixed(2)}×`;
    if (PR_FIJO === null && fps < 50 && pr > 0.75) { if (++lentos >= 2) { pr = Math.max(0.75, pr - 0.25); renderer.setPixelRatio(pr); lentos = 0; } } else lentos = 0;
    acc = 0; cuadros = 0;
  }
}

cargar().then(() => {
  aplicarLuz(0);
  renderer.compile(scene, camera);
  $("cargando").remove();
  renderer.setAnimationLoop(bucle);
  if (!params.has("quieto")) intro = setTimeout(() => viaje("interior", 5.5), 2400);
  window.__listo = true;
}).catch((e) => { console.error(e); $("cargando").textContent = "No se pudo abrir el modelo: " + e.message; });

window.__app = { THREE, camera, controls, viaje, recorrer, visitaGuiada, teclas, OBST, choca, TRAMOS, enRuta, renderer, scene,
  get paseo() { return paseo; }, get modo() { return modo; }, get visita() { return visita; }, info: () => renderer.info.render,
  // grabación de video: detiene el reloj y avanza cuadro por cuadro con un paso fijo
  grabar: () => { window.__video = true; renderer.setAnimationLoop(null); clearTimeout(intro); },
  cuadro: (dt) => bucle(dt), get controlsOn() { return controls.enabled; },
  noche: (k) => { nocheObj = k; },
  ponerNoche: (k) => { nocheObj = noche = k; aplicarLuz(k); }, saltar: () => { if (tween) tween.u = 1 - 1e-6; } };
