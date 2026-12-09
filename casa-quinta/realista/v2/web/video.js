// Recorrido en video de la versión 2 (casa armada en el lote): la luz viene horneada en Cycles (día y noche)
// y la cámara sigue un guion de tomas. Se graba cuadro a cuadro desde Playwright: window.__v.cuadro(t).
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";

const $ = (id) => document.getElementById(id);
const dato = (id) => $(id).textContent.trim();
const ESC = JSON.parse(dato("escalas-datos"));
const P = (x, y, z) => new THREE.Vector3(x, z, -y);          // coordenadas del plano -> three

// ===================================================================== renderer y escena
// ?ss=2: supermuestreo en vez de MSAA (el MSAA de SwiftShader deja huecos de subpíxel en aristas compartidas)
const SS = parseFloat(new URLSearchParams(location.search).get("ss") || "0");
const renderer = new THREE.WebGLRenderer({ antialias: !SS, preserveDrawingBuffer: true, logarithmicDepthBuffer: true /* sin parpadeo entre caras cercanas, aun de lejos */ });
renderer.setPixelRatio(SS || 1);
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.AgXToneMapping;
$("app").appendChild(renderer.domElement);
const ANISO = Math.min(8, renderer.capabilities.getMaxAnisotropy());
const scene = new THREE.Scene();
const NIEBLA = [new THREE.Color(0xc9d6e2), new THREE.Color(0x0b1020)];
scene.fog = new THREE.Fog(NIEBLA[0].clone(), 90, 420);
const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.08, 800);

// ---- cielo con nubes (foto equirectangular), girado para que su sol coincida con el sol del horneado
const SOL = new THREE.Vector3(-0.30, 0.70, 0.65).normalize();  // hacia el sol, en coordenadas three
const cieloMat = new THREE.MeshBasicMaterial({ side: THREE.BackSide, fog: false, toneMapped: false, depthWrite: false });
const cielo = new THREE.Mesh(new THREE.SphereGeometry(600, 64, 32), cieloMat);
cielo.renderOrder = -2; scene.add(cielo);
{
  const uSol = 0.60;                                             // posición horizontal del sol en la foto
  const a = (x, z) => Math.atan2(-z, x);
  cielo.rotation.y = a(SOL.x, SOL.z) - a(-Math.cos(2 * Math.PI * uSol), Math.sin(2 * Math.PI * uSol));
}

// ---- luces para lo que no lleva luz horneada (árboles, palmeras, matas)
const sol = new THREE.DirectionalLight(0xffe2bd, 1);
sol.position.copy(SOL).multiplyScalar(50); scene.add(sol);
const hemi = new THREE.HemisphereLight(0xbfd4ea, 0x5a6b3c, 1); scene.add(hemi);

// ===================================================================== luz horneada
const MEZCLA = { value: 0 };
const TROZO = THREE.ShaderChunk.lights_fragment_maps
  .replace("vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );",
    "vec4 lightMapTexel = mix( texture2D( lightMap, vLightMapUv ) * lmEscA, texture2D( lightMapB, vLightMapUv ) * lmEscB, lmMezcla );\n\tlightMapTexel.rgb = mix( vec3( dot( lightMapTexel.rgb, vec3( 0.3333 ) ) ), lightMapTexel.rgb, lmSat );")
  .replace("iblIrradiance += getIBLIrradiance( geometryNormal );", "");
const MATS = [], encendibles = [];
const MATE = /^(cesped|pared|cielo|lino|tela_|algodon|yute|lana_|ladrillo|concreto|pantalla|piso_balcon|revoque|fachada|grafito|piedra|deck|canto|laja|vereda|borde|empedrado|lona)/;
function horneado(mat, lm) {
  const m = mat.clone();
  m.lightMap = lm.dia; m.lightMapIntensity = 1;
  // el rebote del pasto tiñe de verde los cielorrasos: en ellos la luz se lleva casi a gris
  const sat = /^cielo|^sofito/.test(m.name) ? 0.3 : /^(pared|blanco)/.test(m.name) ? 0.75 : 1.0;
  const u = { lightMapB: { value: lm.noche }, lmEscA: { value: Math.PI * lm.escDia }, lmEscB: { value: Math.PI * lm.escNoche }, lmMezcla: MEZCLA, lmSat: { value: sat } };
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.fragmentShader = sh.fragmentShader
      .replace("void main() {", "uniform sampler2D lightMapB;\nuniform float lmEscA, lmEscB, lmMezcla, lmSat;\nvoid main() {")
      .replace("#include <lights_fragment_begin>", "#include <lights_fragment_begin>\n\t// la luz ya está horneada: las luces en vivo (solo para la vegetación) no la tocan\n\tirradiance = vec3( 0.0 ); reflectedLight.directDiffuse = vec3( 0.0 ); reflectedLight.directSpecular = vec3( 0.0 );")
      .replace("#include <lights_fragment_maps>", TROZO);
  };
  // cada combinación de uniformes necesita su programa: con un programa compartido onBeforeCompile no corre y los uniformes quedan viejos
  const clave = "horneado-" + lm.escDia + "-" + lm.escNoche + "-" + sat;
  m.customProgramCacheKey = () => clave;
  m.userData.env = m.metalness > 0.5 ? 1.0 : MATE.test(m.name) || (m.roughness >= 0.8 && !m.roughnessMap) ? 0 : 0.3;
  for (const k of ["map", "normalMap", "roughnessMap", "metalnessMap"]) if (m[k]) m[k].anisotropy = ANISO;
  MATS.push(m);
  return m;
}
const matVidrio = new THREE.MeshPhysicalMaterial({ color: 0xe8f0f0, roughness: 0.03, metalness: 0, transparent: true, opacity: 0.12, envMapIntensity: 1.3, depthWrite: false });

// ---- agua de la piscina: transparente, con reflejo del cielo y oleaje animado
function texturaOlas() {
  const n = 256, cv = document.createElement("canvas"); cv.width = cv.height = n;
  const ctx = cv.getContext("2d"), img = ctx.createImageData(n, n);
  const h = new Float32Array(n * n);
  const ondas = Array.from({ length: 14 }, (_, i) => ({ kx: Math.round(Math.cos(i * 2.3) * (2 + i % 5)), ky: Math.round(Math.sin(i * 2.3) * (2 + i % 4)), f: Math.random() * 6.28, a: 1 / (1 + i * 0.35) }));
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let v = 0; for (const o of ondas) v += o.a * Math.sin(2 * Math.PI * (o.kx * x + o.ky * y) / n + o.f); h[y * n + x] = v;
  }
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const dx = h[y * n + (x + 1) % n] - h[y * n + (x - 1 + n) % n], dy = h[((y + 1) % n) * n + x] - h[((y - 1 + n) % n) * n + x];
    const v = new THREE.Vector3(-dx * 0.6, -dy * 0.6, 1).normalize(), i = 4 * (y * n + x);
    img.data[i] = (v.x * 0.5 + 0.5) * 255; img.data[i + 1] = (v.y * 0.5 + 0.5) * 255; img.data[i + 2] = (v.z * 0.5 + 0.5) * 255; img.data[i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(2.2, 2.2); return t;
}
const olas = texturaOlas(), olas2 = olas.clone(); olas2.repeat.set(1.3, 1.3);
const matAgua = new THREE.MeshPhysicalMaterial({ color: 0x9fe3ea, roughness: 0.02, metalness: 0, transparent: true, opacity: 0.38,
  normalMap: olas, normalScale: new THREE.Vector2(0.18, 0.18), envMapIntensity: 1.0, depthWrite: false, emissive: 0x2fb8d8, emissiveIntensity: 0 });

async function base64(id) {
  const s = dato(id);
  try { return await (await fetch("data:application/octet-stream;base64," + s)).arrayBuffer(); }
  catch { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a.buffer; }
}
async function imagen(id, lm = true) {
  const t = await new THREE.TextureLoader().loadAsync("data:image/jpeg;base64," + dato(id));
  t.colorSpace = THREE.SRGBColorSpace;
  if (lm) { t.flipY = false; t.channel = 1; }
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = ANISO;
  return t;
}

const GRUPOS = ["PB", "PA", "EXT", "MUR", "VEC"];
const hojas = [];
let fondo = null;
async function cargar() {
  const [buf, nubes, ...lms] = await Promise.all([base64("glb"), imagen("cielo", false), ...GRUPOS.flatMap((g) => [imagen(`lm-${g}_dia`), imagen(`lm-${g}_noche`)])]);
  cieloMat.map = nubes; cieloMat.needsUpdate = true;
  // reflejos: el mismo cielo
  const pm = new THREE.PMREMGenerator(renderer);
  const eq = nubes.clone(); eq.mapping = THREE.EquirectangularReflectionMapping; eq.needsUpdate = true;
  scene.environment = pm.fromEquirectangular(eq).texture;
  const LM = {};
  GRUPOS.forEach((g, i) => { LM[g] = { dia: lms[2 * i], noche: lms[2 * i + 1], escDia: ESC[g + "_dia"], escNoche: ESC[g + "_noche"] }; });
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(buf, "");
  for (const r of [...gltf.scene.children]) {
    const g = r.name.slice(0, r.name.indexOf("_"));
    r.traverse((o) => {
      if (!o.isMesh) return;
      o.updateMatrix(); o.matrixAutoUpdate = false;
      if (/AGUA/.test(r.name) || o.material.name === "agua") { o.material = matAgua; o.renderOrder = 1; return; }
      if (/VIDRIO/.test(r.name) || o.material.name === "vidrio") { o.material = matVidrio; o.renderOrder = 2; return; }
      if (o.geometry.attributes.uv1 && LM[g]) {
        o.material = horneado(o.material, LM[g]);
        if (/pantalla|ceiling_lamp_01_glass|aplique/.test(o.material.name)) { o.material.emissive = new THREE.Color(0xffc48a); o.material.emissiveIntensity = 0; encendibles.push(o.material); }
        return;
      }
      // vegetación: iluminada en vivo (sol + cielo), con su sombra propia en el color de cada vértice
      const m = o.material.clone();
      if (o.geometry.attributes.color) { m.vertexColors = true; m.color = new THREE.Color(1, 1, 1); m.side = THREE.DoubleSide; m.map = null; }
      m.roughness = 0.85; m.metalness = 0; m.envMapIntensity = 0.15;
      o.material = m; hojas.push(m);
    });
    scene.add(r);
  }
  // pasto más allá de lo horneado
  const ces = MATS.find((m) => m.name === "cesped2");
  if (ces) {
    const t = ces.map.clone(); t.repeat.set(1600 / 2, 1600 / 2); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true;
    // anillo alrededor del suelo horneado (x -45..60, y -48.85..50 del plano): no tapa la piscina ni la calle
    const sh = new THREE.Shape([new THREE.Vector2(-800, -800), new THREE.Vector2(800, -800), new THREE.Vector2(800, 800), new THREE.Vector2(-800, 800)]);
    sh.holes.push(new THREE.Path([new THREE.Vector2(-44.5, -49.0 + 0.5), new THREE.Vector2(59.5, -49.0 + 0.5), new THREE.Vector2(59.5, 49.5), new THREE.Vector2(-44.5, 49.5)]));
    const geo = new THREE.ShapeGeometry(sh);
    const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, geo.attributes.position.getX(i) / 2, geo.attributes.position.getY(i) / 2);
    t.repeat.set(1, 1);
    fondo = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: t }));
    fondo.rotation.x = -Math.PI / 2; fondo.position.y = -0.222;
    const c = (v) => new THREE.Color().setRGB(...v);
    fondo.userData.luz = [c(ESC.VEC_dia_medio), c(ESC.VEC_noche_medio)];
    scene.add(fondo);
  }
  // intensidad de las luces en vivo a partir del mapa de luz del pasto (que da lo mismo que en el render)
  const sombra = (ESC.VEC_dia_medio[0] + ESC.VEC_dia_medio[1] + ESC.VEC_dia_medio[2]) / 3;
  sol.userData.base = Math.PI * ESC.EXT_dia * 0.85 / 0.70; hemi.userData.base = Math.PI * sombra * 0.35;
  aplicarLuz(0);
  // espejo del baño de la planta alta: refleja el baño (una captura cúbica fija), no el cielo de afuera
  const espejos = [];
  scene.traverse((o) => { if (o.isMesh && /^espejo/.test(o.material.name)) espejos.push(o); });
  for (const o of espejos) {
    const c = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3());
    if (c.y < 3) continue;
    const rt = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType });
    const cc = new THREE.CubeCamera(0.05, 60, rt);
    cc.position.set(c.x, c.y - 0.1, c.z + 0.75);              // 75 cm delante del espejo, dentro del baño
    o.visible = false; cc.update(renderer, scene); o.visible = true;
    o.material.envMap = rt.texture; o.material.needsUpdate = true;
  }
  // superficies brillantes de la mini cocina de la planta alta (hornallas, vidrio de la placa, pileta, griferías): con el cielo
  // de afuera se veían celestes; sus triángulos pasan a una malla propia que refleja la cocina (una captura cúbica fija desde su centro)
  for (const z of REFLEJO_LOCAL) {
    const [x0, y0, z0, x1, y1, z1] = z.caja, v = new THREE.Vector3();
    const brillantes = [];
    scene.traverse((o) => { if (o.isMesh && MATS.includes(o.material) && o.material.userData.env > 0) brillantes.push(o); });
    const propias = [];
    for (const o of brillantes) {
      const g = o.geometry, P = g.attributes.position, I = g.index;
      if (!I) continue;
      const dentro = [], fuera = [];
      for (let k = 0; k < I.count; k += 3) {
        v.set(0, 0, 0);
        for (let j = 0; j < 3; j++) v.add(new THREE.Vector3().fromBufferAttribute(P, I.getX(k + j)));
        v.multiplyScalar(1 / 3).applyMatrix4(o.matrixWorld);            // (x, z, -y) del plano
        const en = v.x > x0 && v.x < x1 && -v.z > y0 && -v.z < y1 && v.y > z0 && v.y < z1;
        (en ? dentro : fuera).push(I.getX(k), I.getX(k + 1), I.getX(k + 2));
      }
      if (!dentro.length) continue;
      const g2 = new THREE.BufferGeometry();
      for (const [n, a] of Object.entries(g.attributes)) g2.setAttribute(n, a);
      g2.setIndex(dentro); g.setIndex(fuera);
      const m2 = o.material.clone();
      m2.onBeforeCompile = o.material.onBeforeCompile; m2.customProgramCacheKey = o.material.customProgramCacheKey;
      MATS.push(m2);
      const o2 = o.clone(); o2.geometry = g2; o2.material = m2; o.parent.add(o2); propias.push(o2);
    }
    const rt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
    const cc = new THREE.CubeCamera(0.05, 60, rt);
    cc.position.set(z.ojo[0], z.ojo[2], -z.ojo[1]);                // en el aire, en medio de la cocina: no hace falta ocultar nada
    cc.update(renderer, scene);
    for (const o of propias) { o.material.envMap = rt.texture; o.material.needsUpdate = true; }
  }
}
// zonas cuyas superficies brillantes reflejan su propio ambiente: caja [x0, y0, z0, x1, y1, z1] y punto de captura [x, y, z] del plano
const REFLEJO_LOCAL = [
  { caja: [7.9, 1.15, 3.0, 11.95, 2.75, 4.8], ojo: [10.6, 1.95, 4.25] },   // mini cocina de la planta alta
];

// ===================================================================== día y noche
const lerp = (a, b, k) => a + (b - a) * k;
const EXPO = [parseFloat(ESC.exposicion ?? 1.0), parseFloat(ESC.exposicion_noche ?? 1.3)];
function aplicarLuz(k) {
  MEZCLA.value = k;
  renderer.toneMappingExposure = lerp(EXPO[0], EXPO[1], k);
  cieloMat.color.setRGB(lerp(1, 0.035, k), lerp(1, 0.05, k), lerp(1, 0.1, k));
  scene.fog.color.lerpColors(NIEBLA[0], NIEBLA[1], k);
  for (const m of MATS) m.envMapIntensity = m.userData.env * lerp(1, 0.05, k);
  for (const m of encendibles) m.emissiveIntensity = lerp(0, 2.5, k);
  sol.intensity = (sol.userData.base ?? 3) * (1 - k);
  hemi.intensity = (hemi.userData.base ?? 1) * lerp(1, 0.04, k);
  matAgua.emissiveIntensity = lerp(0, 0.9, k); matAgua.envMapIntensity = lerp(1, 0.15, k);
  matVidrio.envMapIntensity = lerp(1.3, 0.1, k);
  if (fondo) fondo.material.color.lerpColors(fondo.userData.luz[0], fondo.userData.luz[1], k);
}

// ===================================================================== guion de cámara
// Cada toma: puntos de la cámara y del punto mirado (coordenadas del plano), duración, letreros.
const TOMAS = [
  { t: 9, suave: [1, 0], letreros: [[0.0, "Acceso principal"]],
    pos: [[6.0, -47.5, 1.6], [5.95, -43.5, 1.65], [5.7, -39.6, 2.1], [5.6, -37.3, 4.4], [5.6, -34.5, 5.1]],
    mira: [[6.0, -35.9, 1.4], [6.0, -35.9, 1.5], [5.9, -34, 2.3], [6.0, -20, 1.6], [6.2, -5, 2.2]] },
  { t: 10, letreros: [[0.0, "El terreno · 12 × 42 m"]],
    pos: [[5.6, -34.5, 5.1], [5.0, -28, 3.6], [4.8, -21, 2.4], [5.3, -16.6, 1.75]],
    mira: [[6.2, -5, 2.2], [6.3, -2, 2.6], [6.6, 0, 2.8], [8.6, -9, 1.2]] },
  { t: 9, letreros: [[0.0, "Piscina y solárium"], [0.62, "Muro de la piscina"]],
    pos: [[5.3, -16.6, 1.75], [6.25, -14, 1.7], [6.65, -11, 1.6], [6.8, -8.6, 1.6]],
    mira: [[8.6, -9, 1.2], [10.4, -10.6, 0.3], [11.9, -10.2, 1.1], [11.9, -8.4, 1.3]] },
  { t: 10, letreros: [[0.0, "Deck y solárium"], [0.55, "Quincho y churrasquera"]],
    pos: [[6.8, -8.6, 1.6], [8.3, -6.6, 1.7], [8.6, -4.6, 1.7]],
    mira: [[11.9, -8.4, 1.3], [10.6, 0.5, 1.3], [10.8, 1.6, 1.2]] },
  { t: 11, suave: [0, 1], letreros: [[0.0, "Galería y estar-comedor"]],
    pos: [[8.6, -4.6, 1.7], [7.5, -2.4, 1.68], [6.95, -0.2, 1.65], [6.2, 0.9, 1.6], [4.4, 1.0, 1.6]],
    mira: [[10.8, 1.6, 1.2], [9.5, 2.0, 1.2], [6.0, 3.0, 1.1], [2.5, 3.0, 0.9], [0.8, 3.0, 0.9]] },
  // ---- recorrido por la planta alta (pa: tomas insertadas; el agua queda quieta en ellas, ver tAgua)
  { t: 7, corte: true, pa: true, letreros: [[0.0, "Planta alta · dormitorio"]],
    pos: [[3.2, 3.45, 4.5], [2.75, 3.6, 4.48], [2.35, 3.75, 4.46]],
    mira: [[0.3, 4.4, 3.55], [0.6, 5.9, 3.7], [2.9, 6.1, 3.8]] },
  { t: 7, corte: true, pa: true, letreros: [[0.0, "Planta alta · suite"]],
    pos: [[7.3, 3.45, 4.5], [7.0, 4.4, 4.48], [6.85, 5.5, 4.45]],
    mira: [[4.1, 4.6, 3.6], [4.1, 4.5, 3.55], [4.3, 3.6, 3.6]] },
  { t: 5, corte: true, pa: true, letreros: [[0.0, "Planta alta · baño"]],
    pos: [[8.55, 4.85, 4.45], [8.8, 4.9, 4.45], [9.0, 4.95, 4.45]],
    mira: [[10.3, 6.05, 3.75], [10.9, 5.9, 3.7], [11.4, 5.6, 3.6]] },
  { t: 5, corte: true, pa: true, letreros: [[0.0, "Planta alta · mini cocina"]],
    pos: [[8.75, 2.05, 4.5], [9.25, 2.0, 4.5], [9.7, 1.95, 4.48]],
    mira: [[11.8, 1.6, 3.9], [11.8, 1.85, 3.9], [11.8, 2.1, 3.9]] },
  { t: 8, corte: true, pa: true, suave: [0, 1], letreros: [[0.0, "Planta alta · circulación"]],
    pos: [[0.6, 2.4, 4.5], [2.2, 2.3, 4.5], [4.0, 2.45, 4.52], [5.95, 2.8, 4.55]],
    mira: [[7.5, 1.6, 4.0], [8.0, 1.2, 4.1], [7.0, -1.0, 4.3], [5.9, -1.0, 4.35]] },
  { t: 8, suave: [1, 0], letreros: [[0.0, "Planta alta · sala"]],
    pos: [[5.95, 2.8, 4.55], [5.75, 1.9, 4.55], [5.57, 0.6, 4.45]],
    mira: [[5.9, -1.0, 4.35], [6.4, -6, 3.3], [8.3, -10, 1.2]] },
  { t: 12, letreros: [[0.35, "Fachada posterior"]],
    pos: [[5.57, 0.6, 4.45], [5.6, -3.0, 4.9], [7.6, -8.6, 5.6], [10.4, -13.2, 6.3], [8.0, -19, 7.0], [5.9, -22.5, 7.8]],
    mira: [[8.3, -10, 1.2], [9.0, -12.5, 0.6], [10.0, -8.5, 0.9], [7.2, -1, 2.6], [6.1, 1, 3.0], [5.9, 1.2, 3.1]] },
  { t: 10, suave: [0, 1], letreros: [[0.0, "Vista general"]],
    pos: [[5.9, -22.5, 7.8], [3.0, -30, 12.5], [-5.0, -33, 16.5]],
    mira: [[5.9, 1.2, 3.1], [6.0, -5, 1.6], [6.0, -11, 0.0]] },
];
let inicio = 0;
for (const k of TOMAS) {
  k.t0 = inicio; inicio += k.t;
  k.cp = new THREE.CatmullRomCurve3(k.pos.map((v) => P(...v)), false, "centripetal");
  k.cm = new THREE.CatmullRomCurve3(k.mira.map((v) => P(...v)), false, "centripetal");
}
const DURACION = inicio;
// el oleaje no avanza durante las tomas de la planta alta: así lo que sigue coincide cuadro a cuadro con la grabación anterior
const PA0 = TOMAS.find((q) => q.pa)?.t0 ?? DURACION, PAD = TOMAS.filter((q) => q.pa).reduce((s, q) => s + q.t, 0);
const tAgua = (t) => (t < PA0 ? t : t < PA0 + PAD ? PA0 : t - PAD);
const suavizar = (u, a, b) => {           // arranque y frenado suaves (a, b = 1) o velocidad pareja (0)
  const g = (v) => v * v * (2 - v);
  if (a && b) return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  if (a) return g(u);
  if (b) return 1 - g(1 - u);
  return u;
};

// ===================================================================== cuadro t
const elLetrero = $("letrero"), elTexto = $("letrero-texto"), elFundido = $("fundido"), elTitulo = $("titulo");
let letreroActual = "";
function cuadro(t) {
  t = Math.max(0, Math.min(DURACION - 1e-6, t));
  const k = TOMAS.find((q) => t >= q.t0 && t < q.t0 + q.t);
  const u = (t - k.t0) / k.t, [a, b] = k.suave || [0, 0];
  const e = suavizar(u, a, b);
  camera.position.copy(k.cp.getPointAt(e));
  camera.lookAt(k.cm.getPointAt(e));
  camera.fov = 50; camera.updateProjectionMatrix();
  // letreros
  let txt = ""; for (const [uu, s] of k.letreros || []) if (u >= uu) txt = s;
  const tl = t - k.t0 - (k.letreros || []).reduce((m, [uu]) => (u >= uu ? uu * k.t : m), 0);
  const vis = txt && tl > 0.3 && t - k.t0 < k.t - 0.35 && !(k === TOMAS[0] && t < 4.4) && !(k === TOMAS[TOMAS.length - 1] && u > 0.55);
  if (txt !== letreroActual) { elTexto.textContent = txt; letreroActual = txt; }
  elLetrero.style.opacity = vis ? Math.min(1, (tl - 0.3) / 0.4, (k.t - (t - k.t0) - 0.35) / 0.4) : 0;
  // fundidos: comienzo, corte a la planta alta y final
  let f = Math.max(0, 1 - t / 0.8);
  for (const q of TOMAS) if (q.corte) { const d = t - q.t0; if (d > -0.6 && d < 0.6) f = Math.max(f, 1 - Math.abs(d) / 0.6); }
  f = Math.max(f, (t - (DURACION - 1.0)) / 1.0);
  elFundido.style.opacity = Math.max(0, Math.min(1, f));
  // títulos de apertura y cierre
  const ultima = TOMAS[TOMAS.length - 1];
  if (t < 5) { elTitulo.innerHTML = TIT1; elTitulo.style.opacity = Math.max(0, Math.min(1, (t - 0.6) / 0.8, (4.4 - t) / 0.7)); }
  else if (t > ultima.t0 + ultima.t * 0.55) { elTitulo.innerHTML = TIT2; elTitulo.style.opacity = Math.min(1, (t - ultima.t0 - ultima.t * 0.55) / 1.0); }
  else elTitulo.style.opacity = 0;
  // noche
  const n = ultima.noche, un = (t - ultima.t0) / ultima.t;
  const kn = n && t >= ultima.t0 ? Math.max(0, Math.min(1, (un - n[0]) / (n[1] - n[0]))) : 0;
  aplicarLuz(kn * kn * (3 - 2 * kn));
  // agua
  const ta = tAgua(t);
  olas.offset.set(ta * 0.013, ta * 0.009); olas2.offset.set(-ta * 0.008, ta * 0.011);
  renderer.render(scene, camera);
}
const TIT1 = `<div class="a">Construcciones II · Proyecto final</div><div class="b">Residencia tipo quinta</div><div class="c">Recorrido por el lote y la casa</div>`;
const TIT2 = `<div class="a">Residencia tipo quinta</div><div class="b">Muchas gracias</div><div class="c">Lote de 12 × 42 m · casa de dos plantas · piscina y quincho</div>`;

cargar().then(() => {
  window.__v = { THREE, cuadro, DURACION, camera, scene, renderer, aplicarLuz, P, TOMAS };
  window.__listo = true;
  if (!new URLSearchParams(location.search).has("grabar")) {
    const t0 = performance.now();
    renderer.setAnimationLoop(() => cuadro(((performance.now() - t0) / 1000) % DURACION));
  }
}).catch((e) => { document.body.insertAdjacentHTML("beforeend", `<pre style="position:fixed;top:0;color:red">${e.stack}</pre>`); console.error(e); });
window.addEventListener("resize", () => { renderer.setSize(window.innerWidth, window.innerHeight); camera.aspect = window.innerWidth / window.innerHeight; camera.updateProjectionMatrix(); });
