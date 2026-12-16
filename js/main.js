import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { STLExporter } from 'three/addons/exporters/STLExporter.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { V, fromThree, P, CONFIGS, MATERIALES, construirModelo, envolvente } from './modelo.js';

const $ = (s) => document.querySelector(s);
const fmt = (n, d = 0) => n.toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });

// ---------------------------------------------------------------------------
// Escena
// ---------------------------------------------------------------------------
const vp = $('#viewport');
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.VSMShadowMap;
renderer.localClippingEnabled = true;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.85;
vp.appendChild(renderer.domElement);

const labels = new CSS2DRenderer();
labels.domElement.className = 'capa-etiquetas';
vp.appendChild(labels.domElement);

const scene = new THREE.Scene();
// fondo de estudio: degradado radial claro
const fondo = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 512;
  const g = c.getContext('2d'), grd = g.createRadialGradient(256, 200, 20, 256, 300, 420);
  grd.addColorStop(0, '#4a4d52'); grd.addColorStop(0.55, '#33363a'); grd.addColorStop(1, '#1c1e21');
  g.fillStyle = grd; g.fillRect(0, 0, 512, 512);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
})();
scene.background = fondo;
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.65;

const persp = new THREE.PerspectiveCamera(35, 1, 10, 100000);
const orto = new THREE.OrthographicCamera(-1, 1, 1, -1, -100000, 100000);
let camera = persp;
persp.position.copy(V(4200, -5200, 3000));

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.target.copy(V(0, 0, 400));
controls.screenSpacePanning = true;

const composer = new EffectComposer(renderer);
const pasoRender = new RenderPass(scene, persp);
const pasoAO = new GTAOPass(scene, persp, 800, 600);
pasoAO.updateGtaoMaterial({ radius: 120, distanceExponent: 1.5, thickness: 60, scale: 1.2, samples: 16 });
pasoAO.blendIntensity = 0.9;
composer.addPass(pasoRender); composer.addPass(pasoAO); composer.addPass(new OutputPass());
scene.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 0.5));
const sol = new THREE.DirectionalLight(0xffffff, 2.4);
sol.position.copy(V(2500, -3000, 6000));
sol.castShadow = true;
sol.shadow.mapSize.set(4096, 4096);
sol.shadow.bias = -0.0003; sol.shadow.normalBias = 1; sol.shadow.radius = 14; sol.shadow.blurSamples = 20;
Object.assign(sol.shadow.camera, { left: -2500, right: 2500, top: 2500, bottom: -2500, near: 100, far: 15000 });
scene.add(sol);
const relleno = new THREE.DirectionalLight(0xdfe8ff, 0.8); relleno.position.copy(V(-3000, 2500, 2000)); scene.add(relleno);

const suelo = new THREE.Mesh(new THREE.PlaneGeometry(20000, 20000), new THREE.ShadowMaterial({ opacity: 0.45 }));
suelo.rotation.x = -Math.PI / 2; suelo.receiveShadow = true;
scene.add(suelo);

const rejilla = new THREE.Group();
const g1 = new THREE.GridHelper(8000, 80, 0x50555c, 0x44484e); // 100 mm
const g2 = new THREE.GridHelper(8000, 8, 0x6c737d, 0x6c737d);   // 1 m
g1.position.y = 0.5; g2.position.y = 1;
rejilla.add(g1, g2);
scene.add(rejilla);

// ejes del plano (X rojo, Y verde, Z azul)
const ejes = new THREE.Group();
for (const [d, c, t] of [[[1, 0, 0], 0xd9443f, 'X'], [[0, 1, 0], 0x2e9e5b, 'Y'], [[0, 0, 1], 0x2f6fd6, 'Z']]) {
  ejes.add(new THREE.ArrowHelper(V(...d).normalize(), V(0, 0, 2), 600, c, 60, 30));
  const e = etiqueta(t, 'eje'); e.position.copy(V(d[0] * 680, d[1] * 680, d[2] * 680 + 2)); ejes.add(e);
}
scene.add(ejes);

function etiqueta(texto, clase = 'cota-label') {
  const div = document.createElement('div');
  div.className = clase; div.textContent = texto;
  return new CSS2DObject(div);
}

// ---------------------------------------------------------------------------
// Modelos y cotas por configuración
// ---------------------------------------------------------------------------
const modelos = {}, cotas = {}, envs = {}, cajasEnv = {};
const matCota = new THREE.LineBasicMaterial({ color: 0x0b5cad, depthTest: false, transparent: true });
const matCotaDet = new THREE.LineBasicMaterial({ color: 0xa1420b, depthTest: false, transparent: true });
const matFlecha = new THREE.MeshBasicMaterial({ color: 0x0b5cad, depthTest: false, transparent: true });
const matFlechaDet = new THREE.MeshBasicMaterial({ color: 0xa1420b, depthTest: false, transparent: true });

function cota(grupo, a, b, dir, off, texto, detalle = false) {
  const mat = detalle ? matCotaDet : matCota, mf = detalle ? matFlechaDet : matFlecha;
  const d = new THREE.Vector3(...dir).normalize();
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
  const A2 = A.clone().addScaledVector(d, off), B2 = B.clone().addScaledVector(d, off);
  const ext = 40 * Math.sign(off || 1);
  const pts = [A2, B2];
  if (off !== 0) pts.push(A, A2.clone().addScaledVector(d, ext), B, B2.clone().addScaledVector(d, ext));
  const T = (v) => V(v.x, v.y, v.z);
  const geo = new THREE.BufferGeometry().setFromPoints(pts.map(T));
  const ls = new THREE.LineSegments(geo, mat); ls.renderOrder = 10;
  grupo.add(ls);
  const u = T(B2).sub(T(A2)).normalize();
  for (const [p, s] of [[A2, -1], [B2, 1]]) {
    const c = new THREE.Mesh(new THREE.ConeGeometry(16, 70, 12), mf);
    c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), u.clone().multiplyScalar(s));
    c.position.copy(T(p)).addScaledVector(u, -s * 35); c.renderOrder = 11;
    grupo.add(c);
  }
  const lab = etiqueta(texto, detalle ? 'cota-label detalle' : 'cota-label');
  lab.position.copy(T(A2.clone().add(B2).multiplyScalar(0.5)));
  grupo.add(lab);
}

// ---------------------------------------------------------------------------
// Catálogo de modelos (4 huecos). Cada uno tiene configuraciones A, B y C.
// ---------------------------------------------------------------------------
const CFG_NOMBRES = { A: 'Brazos y palas desplegados', B: 'Brazos desplegados, palas plegadas', C: 'Brazos plegados (transporte)' };
const R_SERIE = { M1: [712.5, -855], M2: [712.5, 855], M3: [-712.5, 822.5], M4: [-712.5, -822.5] };
const MODELOS = {
  serie: {
    nombre: 'T50 original (manual DJI)', corto: 'Original', tipo: 'glb',
    ruta: (c) => globalThis.T50_GLB?.serie?.[c] || `modelo/serie/T50_serie_config_${c}.glb`,
    dims: { A: [2800, 3085, 820], B: [1590, 1900, 820], C: [1115, 750, 900] },
    nota: 'Agras T50 de serie modelado en Blender a partir del manual de usuario v1.0 (p. 11 despiece, p. 39 cotas). Envolventes = ficha oficial DJI. Detalles finos (mangueras, cables, facetas del morro) simplificados; ángulo exacto de las bisagras del plegado C estimado.',
    cotasDetalle: (g, id) => cotasSerie(g, id, true),
  },
  mod: {
    nombre: 'T50 con modificaciones (portatepes)', corto: 'Portatepes', tipo: 'glb',
    ruta: (c) => globalThis.T50_GLB?.mod?.[c] || `modelo/mod/T50_mod_config_${c}.glb`,
    dims: { A: [2800, 3085, 820], B: [1590, 1900, 820], C: [1115, 750, 900] },
    nota: 'T50 de serie sin tren de aterrizaje y con soportes portatepes verticales (90°) de tubo de aluminio Ø30: patín 800, vía 600, dentro de la huella de la barriga 857 × 670. Bandeja perforada 530 × 530 y tepe de sedum 500 × 500 × 80. Holgura mínima: 19 mm entre el tepe (z 120) y las bombas (z 139). Radar trasero reubicado bajo la batería.',
    cotasDetalle: cotasMod,
  },
  custom: {
    nombre: 'T50 portatepes (borrador anterior)', corto: 'Portatepes (borrador)', tipo: 'proc',
    dims: Object.fromEntries(Object.entries(CONFIGS).map(([k, v]) => [k, v.dims])),
    nota: 'Borrador previo, procedural y con medidas heredadas (hélice 38"). Se rehará sobre el T50 original.',
    cotasDetalle: cotasCustom,
  },
  mod39: {
    nombre: 'T50 modificado · medidas del proyecto (hélices 39")', corto: 'Proyecto', tipo: 'glb',
    ruta: (c) => globalThis.T50_GLB?.mod39?.[c] || `modelo/mod39/T50_mod39_config_${c}.glb`,
    dims: { A: [2858, 2685, 790], B: [2030, 1866, 790], C: [1170, 670, 857] },
    nota: 'Variante del modelo 2 ajustada a las envolventes del proyecto. Para cumplirlas: brazos más largos (rotores en x ±929, y ±842,5 delante y ±810 detrás) y hélices de Ø1.000 (≈39") en lugar de 54"; depósito y tapa 30 mm más bajos (alto 790). En C los brazos se cruzarían 9 mm: se resuelve con rótulas de plegado en L supuestas (no del T50 real). Mismos soportes portatepes y tepe; holgura tepe–bombas 19 mm.',
    cotasDetalle: cotasMod39,
  },
  m4: { nombre: 'Modelo 4 (pendiente)', corto: 'Modelo 4', pendiente: true },
  t30serie: {
    nombre: 'T30 original (manual DJI)', corto: 'T30 original', tipo: 'glb', dron: 'Agras T30', pre: 'T30_serie', docs: 't30/serie',
    ruta: (c) => globalThis.T30_GLB?.serie?.[c] || `modelo/t30/serie/T30_serie_config_${c}.glb`,
    dims: { A: [2685, 2858, 790], B: [1866, 2030, 790], C: [1170, 670, 857] },
    nota: 'Agras T30 (hexacóptero) modelado en Blender a partir del manual de usuario v1.4 (p. 8 vista superior, p. 11 descripción general) y la ficha: diagonal entre ejes 2.145, hélices R3820 de 38" (Ø965). M1 delante y M4 detrás. La ficha DJI da 2.858 × 2.685 poniendo primero el ancho; aquí L = proa-popa. Fuselaje, tren y plegado C estimados a partir de los dibujos; envolventes A, B y C = ficha (±5 mm).',
    cotasDetalle: (g, id) => cotasT30(g, id, true),
  },
  t30mod: {
    nombre: 'T30 con portatepes', corto: 'T30 portatepes', tipo: 'glb', dron: 'Agras T30', pre: 'T30_mod', docs: 't30/mod',
    ruta: (c) => globalThis.T30_GLB?.mod?.[c] || `modelo/t30/mod/T30_mod_config_${c}.glb`,
    dims: { A: [2685, 2858, 790], B: [1866, 2030, 790], C: [1170, 670, 857] },
    nota: 'T30 de serie sin tren de aterrizaje y con soportes portatepes verticales (90°) de tubo de aluminio Ø30: patín 680, vía 420, dentro de la barriga 740 × 444. Bandeja perforada 510 × 510 y tepe de sedum 500 × 500 × 80. Holgura tepe–barriga 210. El radar omnidireccional pasa a colgar del travesaño delantero. Dron, palas y medidas sin cambios.',
    cotasDetalle: (g, id) => { cotasT30(g, id, false); cotasT30Mod(g, id); },
  },
};
const clave = (m, c) => `${m}:${c}`;
const loader = new GLTFLoader();
let cargandoMod = false;

function cotasCustom(gd, id) {
  const B = P.barriga, S = P.soporte, T = P.tepe, zt = P.bandeja.z + P.bandeja.e + T.e;
  cota(gd, [-B.L / 2, -B.W / 2, B.z], [B.L / 2, -B.W / 2, B.z], [0, -1, 0], 240, `Barriga ${fmt(B.L)}`, true);
  cota(gd, [-B.L / 2, -B.W / 2, B.z], [-B.L / 2, B.W / 2, B.z], [-1, 0, 0], 240, `Barriga ${fmt(B.W)}`, true);
  cota(gd, [-S.patin / 2, -S.via / 2, 0], [S.patin / 2, -S.via / 2, 0], [0, -1, 0], 120, `Patín ${fmt(S.patin)}`, true);
  cota(gd, [-S.patin / 2, -S.via / 2, 0], [-S.patin / 2, S.via / 2, 0], [-1, 0, 0], 120, `Vía ${fmt(S.via)}`, true);
  cota(gd, [S.patasX, -S.via / 2, 0], [S.patasX, -S.via / 2, B.z], [0, -1, 0], 160, `Soporte ${fmt(B.z)} · 90°`, true);
  cota(gd, [-T.L / 2, T.W / 2, zt], [T.L / 2, T.W / 2, zt], [0, 0, 1], 40, `Tepe ${fmt(T.L)}`, true);
  cota(gd, [T.L / 2, -T.W / 2, zt], [T.L / 2, T.W / 2, zt], [0, 0, 1], 40, `Tepe ${fmt(T.W)}`, true);
  cota(gd, [0, -T.W / 2 + 40, zt], [0, -T.W / 2 + 40, B.z], [0, 1, 0], 0, `Holgura ${fmt(B.z - zt)}`, true);
  if (id !== 'C') {
    const [m1, m2, m3, m4] = P.rotores;
    cota(gd, [m2[0], m2[1], 760], [m1[0], m1[1], 760], [0, 1, 0], 0, `Ejes M1–M2 ${fmt(m1[0] - m2[0])}`, true);
    cota(gd, [m4[0], m4[1], 760], [m1[0], m1[1], 760], [1, 0, 0], 0, `Ejes M1–M4 ${fmt(m1[1] - m4[1])}`, true);
    cota(gd, [m3[0], m3[1], 760], [m1[0], m1[1], 760], [0, 0, 1], 0, `Diagonal ${fmt(Math.hypot(m1[0] - m3[0], m1[1] - m3[1]))}`, true);
    const ex = B.L / 2, ey = B.W / 2, dx = m1[0] - ex, dy = m1[1] - ey, dd = Math.hypot(dx, dy);
    const k = (dd - P.helice / 2) / dd;
    cota(gd, [ex, ey, P.zPalaInf], [ex + dx * k, ey + dy * k, P.zPalaInf], [0, 0, 1], 0, `Hélice–barriga ${fmt(dd - P.helice / 2)}`, true);
  }
  if (id === 'A') {
    const [x, y] = P.rotores[3];
    cota(gd, [x - P.helice / 2, y, P.zPalaSup], [x + P.helice / 2, y, P.zPalaSup], [0, -1, 0], 0, 'Ø965 (38")', true);
  }
  if (id === 'C') {
    cota(gd, [530, -280, 857], [530, 280, 857], [0, 0, 1], 120, 'Ejes brazos 560', true);
    cota(gd, [-530, -280, 857], [530, -280, 857], [0, 0, 1], 120, 'Ejes brazos 1.060', true);
  }
}

// Cotas del T50 de serie (medidas del manual, p. 39, y del modelo de Blender)
function cotasSerie(gd, id, tren = true) {
  const { M1, M2, M3, M4 } = R_SERIE;
  if (id !== 'C') {
    cota(gd, [M1[0], M1[1], 880], [M2[0], M2[1], 880], [1, 0, 0], 0, `L1 ejes delanteros ${fmt(M2[1] - M1[1])}`, true);
    cota(gd, [M4[0], M4[1], 880], [M3[0], M3[1], 880], [-1, 0, 0], 0, `L2 ejes traseros ${fmt(M3[1] - M4[1])}`, true);
    cota(gd, [M4[0], M4[1], 880], [M1[0], M1[1], 880], [0, -1, 0], 0, `L3 ${fmt(M1[0] - M4[0])}`, true);
    cota(gd, [M3[0], M3[1], 900], [M1[0], M1[1], 900], [0, 0, 1], 0, `Diagonal ${fmt(Math.hypot(M1[0] - M3[0], M1[1] - M3[1]))}`, true);
    // alturas de brazos y hélices (lado derecho, motores M1 y M4)
    cota(gd, [M1[0], M1[1], 0], [M1[0], M1[1], 523], [0, -1, 0], 260, 'Brazo del. 523', true);
    cota(gd, [M1[0], M1[1], 364], [M1[0], M1[1], 628], [1, 0, 0], 260, 'Hélices del. 364 / 628', true);
    cota(gd, [M4[0], M4[1], 0], [M4[0], M4[1], 618], [0, -1, 0], 260, 'Brazo tras. 618', true);
    cota(gd, [M4[0], M4[1], 459], [M4[0], M4[1], 723], [-1, 0, 0], 260, 'Hélices tras. 459 / 723', true);
  }
  if (id === 'A') {
    const [x, y] = M4;
    cota(gd, [x - 687.5, y, 740], [x + 687.5, y, 740], [0, -1, 0], 0, 'Ø1.375 (54")', true);
  }
  // fuselaje, depósito y tren
  cota(gd, [-439, 245, 785], [495, 245, 785], [0, 1, 0], 160, 'Fuselaje 934', true);
  cota(gd, [495, -245, 785], [495, 245, 785], [1, 0, 0], 160, 'Fuselaje 490', true);
  cota(gd, [-125, -205, 230], [268, -205, 230], [0, -1, 0], 0, 'Depósito 393', true);
  if (tren) {
    cota(gd, [-435, -290, 0], [375, -290, 0], [0, -1, 0], 260, 'Tren largo 810', true);
    cota(gd, [375, -290, 0], [375, 290, 0], [1, 0, 0], 200, 'Vía tren 580 (ejes)', true);
    cota(gd, [-603 / 2 - 26, 0, 0], [-603 / 2 - 26, 0, 230], [0, 0, 0], 0, 'Fondo depósito 230', true);
    cota(gd, [100, 0, 0], [100, 0, 139], [0, 0, 0], 0, 'Bombas 139', true);
  }
  if (id === 'C') {
    cota(gd, [-481, -298.5, 960], [-481, 298.5, 960], [0, 0, 1], 0, 'Cabezas 597', true);
    cota(gd, [-481, -298.5, 960], [481, -298.5, 960], [0, 0, 1], 0, 'Cabezas 962', true);
  }
}

// Cotas del T50 modificado: las del T50 sin tren + soportes portatepes
function cotasMod(gd, id) {
  cotasSerie(gd, id, false);
  cota(gd, [-428.5, -335, 455], [428.5, -335, 455], [0, -1, 0], 120, 'Barriga 857', true);
  cota(gd, [-428.5, -335, 455], [-428.5, 335, 455], [-1, 0, 0], 120, 'Barriga 670', true);
  cota(gd, [-400, -300, 0], [400, -300, 0], [0, -1, 0], 140, 'Patín 800', true);
  cota(gd, [-400, -300, 0], [-400, 300, 0], [-1, 0, 0], 140, 'Vía 600 (ejes)', true);
  cota(gd, [-220, -300, 0], [340, -300, 0], [0, -1, 0], 60, 'Patas 560', true);
  cota(gd, [340, -300, 15], [340, -300, 366], [1, 0, 0], 120, 'Pata del. 351 · 90°', true);
  cota(gd, [-220, -300, 15], [-220, -300, 425], [-1, 0, 0], 120, 'Pata tras. 410 · 90°', true);
  cota(gd, [-265, 265, 40], [265, 265, 40], [0, 1, 0], 120, 'Bandeja 530', true);
  cota(gd, [-250, -250, 120], [250, -250, 120], [0, 0, 1], 20, 'Tepe 500', true);
  cota(gd, [250, -250, 120], [250, 250, 120], [0, 0, 1], 20, 'Tepe 500', true);
  cota(gd, [0, 0, 0], [0, 0, 120], [0, 0, 0], 0, 'Alto tepe 120', true);
  cota(gd, [100, 40, 120], [100, 40, 139], [0, 0, 0], 0, 'Holgura bombas 19', true);
  cota(gd, [-60, 40, 120], [-60, 40, 230], [0, 0, 0], 0, 'Holgura depósito 110', true);
}

// Cotas del modelo 3 (medidas del proyecto, hélices 39")
const R_39 = { M1: [929, -842.5], M2: [929, 842.5], M3: [-929, 810], M4: [-929, -810] };
function cotasMod39(gd, id) {
  const { M1, M2, M3, M4 } = R_39;
  if (id !== 'C') {
    cota(gd, [M1[0], M1[1], 880], [M2[0], M2[1], 880], [1, 0, 0], 0, `Ejes delanteros ${fmt(M2[1] - M1[1])}`, true);
    cota(gd, [M4[0], M4[1], 880], [M3[0], M3[1], 880], [-1, 0, 0], 0, `Ejes traseros ${fmt(M3[1] - M4[1])}`, true);
    cota(gd, [M4[0], M4[1], 880], [M1[0], M1[1], 880], [0, -1, 0], 0, `Batalla ${fmt(M1[0] - M4[0])}`, true);
    cota(gd, [M3[0], M3[1], 900], [M1[0], M1[1], 900], [0, 0, 1], 0, `Diagonal ${fmt(Math.hypot(M1[0] - M3[0], M1[1] - M3[1]))}`, true);
    cota(gd, [M1[0], M1[1], 363], [M1[0], M1[1], 627], [1, 0, 0], 200, 'Hélices del. 363 / 627', true);
    cota(gd, [M4[0], M4[1], 458], [M4[0], M4[1], 722], [-1, 0, 0], 200, 'Hélices tras. 458 / 722', true);
  }
  if (id === 'A') cota(gd, [M4[0] - 500, M4[1], 740], [M4[0] + 500, M4[1], 740], [0, -1, 0], 0, 'Ø1.000 (≈39")', true);
  cota(gd, [-428.5, -335, 455], [428.5, -335, 455], [0, -1, 0], 120, 'Barriga 857', true);
  cota(gd, [-428.5, -335, 455], [-428.5, 335, 455], [-1, 0, 0], 120, 'Barriga 670', true);
  cota(gd, [-400, -300, 0], [400, -300, 0], [0, -1, 0], 140, 'Patín 800', true);
  cota(gd, [-400, -300, 0], [-400, 300, 0], [-1, 0, 0], 140, 'Vía 600 (ejes)', true);
  cota(gd, [-250, -250, 120], [250, -250, 120], [0, 0, 1], 20, 'Tepe 500', true);
  cota(gd, [100, 40, 120], [100, 40, 139], [0, 0, 0], 0, 'Holgura bombas 19', true);
  if (id === 'C') {
    cota(gd, [-508.5, -258.5, 960], [508.5, -258.5, 960], [0, 0, 1], 0, 'Cabezas 1.017', true);
    cota(gd, [508.5, -258.5, 960], [508.5, 258.5, 960], [0, 0, 1], 0, 'Cabezas 517', true);
  }
}

// Cotas del T30 (manual v1.4 y modelo de Blender). Rotores: M1 delante, M4 detrás, diagonales a (±504, ±946,5)
const R_T30 = { M1: [860, 0], M2: [504, 946.5], M3: [-504, 946.5], M4: [-860, 0], M5: [-504, -946.5], M6: [504, -946.5] };
function cotasT30(gd, id, tren = true) {
  const { M1, M2, M3, M4, M5, M6 } = R_T30;
  if (id !== 'C') {
    cota(gd, [M4[0], 0, 760], [M1[0], 0, 760], [0, 0, 1], 0, `Ejes M1–M4 ${fmt(M1[0] - M4[0])}`, true);
    cota(gd, [M2[0], M6[1], 760], [M2[0], M2[1], 760], [1, 0, 0], 0, `Ejes M2–M6 ${fmt(M2[1] - M6[1])}`, true);
    cota(gd, [M3[0], M3[1], 760], [M2[0], M2[1], 760], [0, 1, 0], 0, `Ejes M2–M3 ${fmt(M2[0] - M3[0])}`, true);
    cota(gd, [M5[0], M5[1], 780], [M2[0], M2[1], 780], [0, 0, 1], 0, `Diagonal ${fmt(Math.hypot(M2[0] - M5[0], M2[1] - M5[1]))}`, true);
    cota(gd, [M6[0], M6[1], 0], [M6[0], M6[1], 689], [1, 0, 0], 200, 'Hélice 689', true);
  }
  if (id === 'A') cota(gd, [M1[0], -482.5, 740], [M1[0], 482.5, 740], [1, 0, 0], 0, 'Ø965 (38")', true);
  cota(gd, [-360, 222, 700], [415, 222, 700], [0, 1, 0], 140, 'Fuselaje 775', true);
  cota(gd, [415, -222, 700], [415, 222, 700], [1, 0, 0], 140, 'Fuselaje 444', true);
  if (tren) {
    cota(gd, [-202, -272, 0], [369, -272, 0], [0, -1, 0], 200, 'Tren 571', true);
    cota(gd, [369, -272, 0], [369, 272, 0], [1, 0, 0], 200, 'Vía tren 544 (ejes)', true);
    cota(gd, [-100, 0, 0], [-100, 0, 330], [0, 0, 0], 0, 'Barriga 330', true);
  }
  if (id === 'C') {
    cota(gd, [-584, -334, 857], [584, -334, 857], [0, 0, 1], 60, 'Plegado 1.168', true);
    cota(gd, [584, -334, 857], [584, 334, 857], [0, 0, 1], 60, 'Plegado 668', true);
  }
}
function cotasT30Mod(gd, id) {
  cota(gd, [-360, -222, 330], [380, -222, 330], [0, -1, 0], 120, 'Barriga 740', true);
  cota(gd, [-360, -222, 330], [-360, 222, 330], [-1, 0, 0], 120, 'Barriga 444', true);
  cota(gd, [-345, -210, 0], [335, -210, 0], [0, -1, 0], 160, 'Patín 680', true);
  cota(gd, [-345, -210, 0], [-345, 210, 0], [-1, 0, 0], 160, 'Vía 420 (ejes)', true);
  cota(gd, [-290, -210, 0], [270, -210, 0], [0, -1, 0], 80, 'Patas 560', true);
  cota(gd, [270, -210, 15], [270, -210, 307], [1, 0, 0], 120, 'Pata 292 · 90°', true);
  cota(gd, [-260, -250, 120], [240, -250, 120], [0, 0, 1], 20, 'Tepe 500', true);
  cota(gd, [240, -250, 120], [240, 250, 120], [0, 0, 1], 20, 'Tepe 500', true);
  cota(gd, [-10, 0, 0], [-10, 0, 120], [0, 0, 0], 0, 'Alto tepe 120', true);
  cota(gd, [-100, 40, 120], [-100, 40, 330], [0, 0, 0], 0, 'Holgura 210', true);
}

// nombre de grupo a partir del nombre de la pieza del GLB
function grupoDe(n) {
  const t = n.toLowerCase();
  if (/aspersor|boquilla|válvula|manguera/.test(t)) return 'Aspersión';
  if (/hélice|pala|punta/.test(t)) return 'Hélices';
  if (/motor|góndola|esc|rótulo/.test(t)) return 'Motores';
  if (/brazo|bisagra|abrazadera/.test(t)) return 'Brazos';
  if (/tepe|sedum/.test(t)) return 'Carga (tepe de sedum)';
  if (cargandoMod) { if (/pata|patín|travesaño|racor|brida|tapón|bandeja|tornillo brida/.test(t)) return 'Soportes portatepes'; }
  if (/tren|pata|patín|taco|travesaño/.test(t)) return 'Tren de aterrizaje';
  if (/depósito|tanque|tapa|bomba/.test(t)) return 'Depósito';
  if (/aspersor|lanza|manguera|boquilla/.test(t)) return 'Aspersión';
  return 'Fuselaje';
}

function cargarGLB(url) {
  return new Promise((ok, ko) => loader.load(url, (g) => ok(g.scene), undefined, ko));
}

async function crearConfig(mod, id) {
  const def = MODELOS[mod];
  let m;
  if (def.tipo === 'glb') {
    m = await cargarGLB(def.ruta(id));
    cargandoMod = mod === 'mod' || mod === 'mod39' || mod === 't30mod';
    m.scale.setScalar(1000); // GLB en metros, visor en mm
    m.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = o.receiveShadow = true;
      o.userData.nombre = o.name || o.parent?.name || 'Pieza';
      o.userData.grupo = grupoDe(o.userData.nombre);
      if (/tepe|sedum/i.test(o.userData.nombre)) o.userData.esCarga = true;
      // la fibra de carbono de Blender es procedural y llega sin color al GLB
      const mt = o.material;
      if (mt && /carbono/i.test(mt.name) && !mt.map && mt.color.getHex() === 0xffffff) { mt.color.setHex(0x161719); mt.metalness = 0.2; mt.roughness = 0.32; }
    });
  } else m = construirModelo(id);
  m.updateMatrixWorld(true);
  const k = clave(mod, id);
  m.visible = false; scene.add(m); modelos[k] = m;
  const mats = new Set(); m.traverse((o) => { if (o.isMesh) [].concat(o.material).forEach((x) => mats.add(x)); });
  materiales[k] = [...mats];
  mats.forEach((x) => { x.userData.op0 = x.opacity; x.userData.tr0 = x.transparent; });
  const e = envolvente(m); envs[k] = e;
  const [L, W, H] = def.dims[id];
  const gp = new THREE.Group(), gd = new THREE.Group();
  const { min: lo, max: hi } = e;
  cota(gp, [lo.x, hi.y, hi.z], [hi.x, hi.y, hi.z], [0, 1, 0], 220, `Largo ${fmt(L)} mm`);
  cota(gp, [hi.x, lo.y, hi.z], [hi.x, hi.y, hi.z], [1, 0, 0], 220, `Ancho ${fmt(W)} mm`);
  cota(gp, [hi.x, lo.y, 0], [hi.x, lo.y, hi.z], [1, -1, 0], 200, `Alto ${fmt(H)} mm`);
  def.cotasDetalle(gd, id);
  gp.visible = gd.visible = false;
  scene.add(gp, gd);
  cotas[k] = { gp, gd };
  const cx = (lo.x + hi.x) / 2, cy = (lo.y + hi.y) / 2;
  const caja = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(L, H, W)),
    new THREE.LineDashedMaterial({ color: 0x2e9e5b, dashSize: 60, gapSize: 40, depthTest: false, transparent: true, opacity: 0.8 }));
  caja.computeLineDistances(); caja.position.copy(V(cx, cy, H / 2)); caja.visible = false; caja.renderOrder = 9;
  scene.add(caja); cajasEnv[k] = caja;
}

// ---------------------------------------------------------------------------
// Estado y UI
// ---------------------------------------------------------------------------
const materiales = {};
const estado = { mod: 'serie', cfg: 'A', modo: 'inspeccionar', girar: false };
const actual = () => clave(estado.mod, estado.cfg);
const chk = (id) => $(id).checked;

function aplicarVisibilidad() {
  const ka = actual();
  for (const k in modelos) {
    const act = k === ka;
    modelos[k].visible = act;
    cotas[k].gp.visible = act && chk('#v-cotas');
    cotas[k].gd.visible = act && chk('#v-detalle');
    cajasEnv[k].visible = act && chk('#v-env');
  }
  rejilla.visible = chk('#v-rejilla');
  ejes.visible = chk('#v-ejes');
  const m = modelos[ka];
  if (m) {
    m.traverse((o) => { if (o.userData.esDisco) o.visible = chk('#v-disco'); if (o.userData.esCarga) o.visible = chk('#v-tepe'); });
    const tr = chk('#v-transp');
    for (const x of materiales[ka]) {
      if (x === MATERIALES.carbono || /carbono|motor|hélice|metal/i.test(x.name)) continue;
      x.transparent = tr || x.userData.tr0; x.opacity = tr ? 0.35 : x.userData.op0; x.depthWrite = !tr; x.needsUpdate = true;
    }
  }
  scene.traverse((o) => { if (o.isCSS2DObject) { let v = true, p = o; while (p) { v = v && p.visible; p = p.parent; } o.element.style.display = v ? '' : 'none'; } });
}

function pintarFicha() {
  const id = estado.cfg, def = MODELOS[estado.mod], dims = def.dims[id], e = envs[actual()];
  const ok = [e.L, e.W, e.H].every((v, i) => Math.abs(v - dims[i]) <= 5);
  $('#ficha').innerHTML = `<table><tr><td>L × An × Al</td><td class="v">${fmt(dims[0])} × ${fmt(dims[1])} × ${fmt(dims[2])}</td><td class="${ok ? 'ok' : 'ko'}" title="Modelo 3D frente a medida ${estado.mod === 'mod39' ? 'del proyecto' : 'oficial'} (±5 mm)">${ok ? '✓' : '⚠'}</td></tr></table>`;
  $('#titulo-cfg').textContent = `${def.corto} · ${id}`;
  $('header h1').textContent = def.dron || 'Agras T50';
  document.querySelectorAll('[data-cfg]').forEach((b) => b.classList.toggle('activo', b.dataset.cfg === id));
  document.querySelectorAll('[data-mod]').forEach((b) => b.classList.toggle('activo', b.dataset.mod === estado.mod));
  document.querySelectorAll('.solo-custom').forEach((el) => { el.style.display = /^mod|t30mod/.test(estado.mod) ? '' : 'none'; });
}

const cargas = {};
function asegurar(mod, id) {
  const k = clave(mod, id);
  if (!cargas[k]) cargas[k] = crearConfig(mod, id);
  return cargas[k];
}

async function setConfig(id, mod = estado.mod) {
  if (!CFG_NOMBRES[id] || !MODELOS[mod] || MODELOS[mod].pendiente) return;
  document.body.classList.add('cargando');
  try { await asegurar(mod, id); } catch (err) {
    console.error(err); $('#titulo-cfg').textContent = `No se pudo cargar ${MODELOS[mod].nombre} (${id})`; document.body.classList.remove('cargando'); return;
  }
  document.body.classList.remove('cargando');
  const cambiaMod = mod !== estado.mod;
  estado.cfg = id; estado.mod = mod;
  limpiarSeleccion(); borrarMedidas();
  aplicarVisibilidad(); pintarFicha(); actualizarSeccionRango(); aplicarSeccion();
  history.replaceState(null, '', `#modelo=${mod}&config=${id}`);
  $('#archivos').innerHTML = MODELOS[mod].tipo === 'glb'
    ? `Archivo original config ${id}: <a href="${MODELOS[mod].ruta(id)}" download="${MODELOS[mod].pre || 'T50_' + mod}_config_${id}.glb">GLB</a> · <a href="docs/${MODELOS[mod].docs || mod}/${MODELOS[mod].pre || 'T50_' + mod}_config_${id}_isometrico.png" target="_blank">render Blender</a>`
    : `Archivos config ${id}: <a href="modelo/T50_custom_config_${id}.glb" download>GLB</a> · <a href="modelo/T50_custom_config_${id}.stl" download>STL</a>`;
  if (cambiaMod) encuadre();
  // precarga del resto de configuraciones del modelo
  for (const c of Object.keys(CFG_NOMBRES)) asegurar(mod, c).catch(() => {});
}

document.querySelectorAll('[data-mod]').forEach((b) => b.addEventListener('click', () => setConfig(estado.cfg, b.dataset.mod)));
document.querySelectorAll('[data-cfg]').forEach((b) => b.addEventListener('click', () => setConfig(b.dataset.cfg)));
document.querySelectorAll('.vis input').forEach((i) => i.addEventListener('change', aplicarVisibilidad));
$('#v-girar').addEventListener('change', (e) => { estado.girar = e.target.checked; });

// ---------------------------------------------------------------------------
// Cámaras y vistas
// ---------------------------------------------------------------------------
function tamano() {
  const w = vp.clientWidth, h = vp.clientHeight;
  renderer.setSize(w, h); labels.setSize(w, h); composer.setSize(w, h);
  persp.aspect = w / h; persp.updateProjectionMatrix();
  const hh = 2000;
  Object.assign(orto, { left: -hh * w / h, right: hh * w / h, top: hh, bottom: -hh });
  orto.updateProjectionMatrix();
}
window.addEventListener('resize', tamano);

function usarCamara(tipo) {
  const nueva = tipo === 'orto' ? orto : persp;
  if (nueva === camera) return;
  const dist = camera.position.distanceTo(controls.target);
  nueva.position.copy(camera.position); nueva.quaternion.copy(camera.quaternion);
  if (nueva === orto) orto.zoom = 2000 / (dist * Math.tan(THREE.MathUtils.degToRad(persp.fov / 2)));
  else {
    const d = 2000 / (orto.zoom * Math.tan(THREE.MathUtils.degToRad(persp.fov / 2)));
    const dirv = camera.position.clone().sub(controls.target).normalize();
    nueva.position.copy(controls.target).addScaledVector(dirv, d);
  }
  nueva.updateProjectionMatrix();
  camera = nueva; controls.object = nueva; pasoRender.camera = nueva; pasoAO.camera = nueva; controls.update();
  document.querySelectorAll('[data-cam]').forEach((b) => b.classList.toggle('activo', b.dataset.cam === tipo));
}
document.querySelectorAll('[data-cam]').forEach((b) => b.addEventListener('click', () => usarCamara(b.dataset.cam)));

const VISTAS = {
  iso: [1, -1.25, 0.75], alzado: [0, -1, 0.0001], perfil: [1, 0, 0.0001], planta: [0, -0.0001, 1], trasera: [-1, 0.9, 0.6],
};
function vista(nombre) {
  const e = envs[actual()];
  const r = Math.max(e.L, e.W, e.H * 2) * 0.62;
  const centro = V(0, 0, e.H / 2);
  const d = V(...VISTAS[nombre]).normalize();
  const dist = r / Math.tan(THREE.MathUtils.degToRad(persp.fov / 2)) * 0.95;
  controls.target.copy(centro);
  camera.position.copy(centro).addScaledVector(d, dist);
  if (camera === orto) { orto.zoom = 2000 / (r * 1.15); orto.updateProjectionMatrix(); }
  if (nombre !== 'iso' && nombre !== 'trasera' && camera !== orto) usarCamara('orto');
  controls.update();
}
document.querySelectorAll('[data-vista]').forEach((b) => b.addEventListener('click', () => vista(b.dataset.vista)));

// ---------------------------------------------------------------------------
// Selección, medición y lectura de coordenadas
// ---------------------------------------------------------------------------
const ray = new THREE.Raycaster();
const ptr = new THREE.Vector2();
const matSel = new THREE.MeshStandardMaterial({ color: 0xffb020, emissive: 0x7a4a00, roughness: 0.4 });
let seleccion = null;

function pick(ev) {
  const r = renderer.domElement.getBoundingClientRect();
  ptr.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ptr, camera);
  const hits = ray.intersectObject(modelos[actual()], true).filter((h) => h.object.visible && h.object.isMesh && !(h.object.userData.esDisco && !chk('#v-disco')));
  if (!chk('#s-activa')) return hits[0];
  return hits.find((h) => seccionPlano.distanceToPoint(h.point) >= 0);
}

function limpiarSeleccion() {
  if (seleccion) { seleccion.material = seleccion.userData.matOrig; seleccion = null; }
  $('#pieza').innerHTML = '';
}
function seleccionar(m) {
  limpiarSeleccion();
  if (!m || m.userData.esDisco) {
    if (m) mostrarPieza(m);
    return;
  }
  seleccion = m; m.userData.matOrig = m.material; m.material = matSel;
  mostrarPieza(m);
}
function mostrarPieza(m) {
  const b = new THREE.Box3().setFromObject(m, true);
  const s = b.getSize(new THREE.Vector3()), c = fromThree(b.getCenter(new THREE.Vector3()));
  $('#pieza').innerHTML = `<h4>${m.userData.nombre}</h4><p class="grupo">${m.userData.grupo}</p>
    <table><tr><td>Caja</td><td>${fmt(s.x)} × ${fmt(s.z)} × ${fmt(s.y)} mm</td></tr>
    <tr><td>Centro</td><td>${fmt(c.x)}, ${fmt(c.y)}, ${fmt(c.z)}</td></tr></table>`;
}

const medidas = new THREE.Group(); scene.add(medidas);
const matMed = new THREE.LineDashedMaterial({ color: 0xd61f69, dashSize: 30, gapSize: 15, depthTest: false, transparent: true });
const matPunto = new THREE.MeshBasicMaterial({ color: 0xd61f69, depthTest: false, transparent: true });
let puntoA = null; const lista = [];

function puntoMarcador(p) {
  const s = new THREE.Mesh(new THREE.SphereGeometry(14, 16, 12), matPunto); s.position.copy(p); s.renderOrder = 12;
  medidas.add(s); return s;
}
function ajustarVertice(h) {
  if (!chk('#m-snap') || !h.face) return h.point.clone();
  const pos = h.object.geometry.attributes.position; let best = null, bd = Infinity;
  for (const i of [h.face.a, h.face.b, h.face.c]) {
    const v = new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(h.object.matrixWorld);
    const d = v.distanceTo(h.point); if (d < bd) { bd = d; best = v; }
  }
  return best;
}
function medir(h) {
  const p = ajustarVertice(h);
  if (!puntoA) { puntoA = { p, m: puntoMarcador(p) }; $('#m-estado').textContent = 'Segundo punto'; return; }
  const a = puntoA.p, b = p; puntoMarcador(b);
  const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([a, b]), matMed); l.computeLineDistances(); l.renderOrder = 12;
  medidas.add(l);
  const A = fromThree(a), B = fromThree(b), d = a.distanceTo(b);
  const lab = etiqueta(`${fmt(d, 1)} mm`, 'cota-label medida'); lab.position.copy(a).add(b).multiplyScalar(0.5); medidas.add(lab);
  lista.push({ d, dx: B.x - A.x, dy: B.y - A.y, dz: B.z - A.z });
  puntoA = null; $('#m-estado').textContent = 'Primer punto';
  pintarMedidas();
}
function pintarMedidas() {
  $('#m-lista').innerHTML = lista.map((m, i) => `<li><b>#${i + 1} ${fmt(m.d, 1)} mm</b><span>ΔX ${fmt(m.dx, 1)} · ΔY ${fmt(m.dy, 1)} · ΔZ ${fmt(m.dz, 1)}</span></li>`).join('') || '';
}
function borrarMedidas() {
  medidas.children.slice().forEach((o) => { medidas.remove(o); if (o.isCSS2DObject) o.element.remove(); });
  lista.length = 0; puntoA = null; pintarMedidas();
  $('#m-estado').textContent = estado.modo === 'medir' ? 'Primer punto' : '';
}
$('#m-borrar').addEventListener('click', borrarMedidas);

function setModo(m) {
  estado.modo = m; puntoA = null;
  document.querySelectorAll('[data-modo]').forEach((b) => b.classList.toggle('activo', b.dataset.modo === m));
  vp.classList.toggle('midiendo', m === 'medir');
  $('#m-estado').textContent = m === 'medir' ? 'Primer punto' : '';
}
document.querySelectorAll('[data-modo]').forEach((b) => b.addEventListener('click', () => setModo(b.dataset.modo)));

let down = null;
renderer.domElement.addEventListener('pointerdown', (e) => { down = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointerup', (e) => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) return;
  const h = pick(e);
  if (estado.modo === 'medir') { if (h) medir(h); }
  else seleccionar(h ? h.object : null);
});
renderer.domElement.addEventListener('pointermove', (e) => {
  const h = pick(e);
  if (h) {
    const c = fromThree(estado.modo === 'medir' ? ajustarVertice(h) : h.point);
    $('#coords').textContent = `${h.object.userData.nombre} · X ${fmt(c.x)}  Y ${fmt(c.y)}  Z ${fmt(c.z)} mm`;
  } else $('#coords').textContent = '';
});
window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') { if (puntoA) { medidas.remove(puntoA.m); puntoA = null; $('#m-estado').textContent = 'Primer punto'; } else limpiarSeleccion(); }
  if (e.target.tagName === 'INPUT') return;
  if (e.key === 'm' || e.key === 'M') setModo(estado.modo === 'medir' ? 'inspeccionar' : 'medir');
  if (['1', '2', '3'].includes(e.key)) setConfig('ABC'[+e.key - 1]);
  if (['q', 'w', 'e', 'r', 't'].includes(e.key)) setConfig(estado.cfg, { q: 'serie', w: 'mod', e: 'mod39', r: 't30serie', t: 't30mod' }[e.key]);
});

// ---------------------------------------------------------------------------
// Sección
// ---------------------------------------------------------------------------
const seccionPlano = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
const NORMALES = { x: new THREE.Vector3(-1, 0, 0), y: new THREE.Vector3(0, 0, 1), z: new THREE.Vector3(0, -1, 0) };
function actualizarSeccionRango() {
  const e = envs[actual()], eje = $('#s-eje').value, s = $('#s-pos');
  const [lo, hi] = [e.min[eje], e.max[eje]];
  s.min = Math.floor(lo); s.max = Math.ceil(hi);
  if (+s.value < lo || +s.value > hi) s.value = eje === 'z' ? Math.round(e.H / 2) : 0;
  aplicarSeccion();
}
function aplicarSeccion() {
  const on = chk('#s-activa'), eje = $('#s-eje').value, v = +$('#s-pos').value;
  seccionPlano.normal.copy(NORMALES[eje]); seccionPlano.constant = v;
  const planes = on ? [seccionPlano] : [];
  [...new Set([...Object.values(MATERIALES), ...Object.values(materiales).flat(), matSel])].forEach((m) => { m.clippingPlanes = planes; m.clipShadows = true; m.needsUpdate = true; });
  $('#s-valor').textContent = `≤ ${fmt(v)} mm`;
}
$('#s-activa').addEventListener('change', aplicarSeccion);
$('#s-eje').addEventListener('change', actualizarSeccionRango);
$('#s-pos').addEventListener('input', aplicarSeccion);

// ---------------------------------------------------------------------------
// Exportación
// ---------------------------------------------------------------------------
function descargar(blob, nombre) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nombre; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function copiaSolida(id) {
  if (MODELOS[estado.mod].tipo === 'glb') { const c = modelos[actual()].clone(true); c.scale.setScalar(1); return c; }
  const c = construirModelo(id);
  const fuera = []; c.traverse((o) => { if (o.userData.esDisco) fuera.push(o); });
  fuera.forEach((o) => o.parent.remove(o));
  const inst = []; c.traverse((o) => { if (o.isInstancedMesh) inst.push(o); });
  for (const im of inst) {
    const grp = new THREE.Group(); grp.name = im.name; const mt = new THREE.Matrix4();
    for (let i = 0; i < im.count; i++) {
      im.getMatrixAt(i, mt);
      const m = new THREE.Mesh(im.geometry, im.material); m.applyMatrix4(mt); m.name = im.name; grp.add(m);
    }
    im.parent.add(grp); im.parent.remove(im);
  }
  return c;
}
const nombreArchivo = (id) => `T50_${estado.mod}_config_${id}`;
export function exportarGLB(id) {
  const raiz = new THREE.Group(); raiz.name = `${nombreArchivo(id)}`;
  const m = copiaSolida(id); m.scale.setScalar(0.001); raiz.add(m); // glTF en metros
  return new Promise((ok, ko) => new GLTFExporter().parse(raiz, (r) => ok(new Blob([r], { type: 'model/gltf-binary' })), ko, { binary: true }));
}
export function exportarSTL(id) {
  const m = copiaSolida(id); if (MODELOS[estado.mod].tipo === 'glb') m.scale.setScalar(1000);
  m.rotation.x = Math.PI / 2; m.updateMatrixWorld(true); // Z arriba, mm
  const dv = new STLExporter().parse(m, { binary: true });
  return new Blob([dv], { type: 'model/stl' });
}
$('#e-glb').addEventListener('click', async () => descargar(await exportarGLB(estado.cfg), `${nombreArchivo(estado.cfg)}.glb`));
$('#e-stl').addEventListener('click', () => descargar(exportarSTL(estado.cfg), `${nombreArchivo(estado.cfg)}.stl`));
$('#e-png').addEventListener('click', () => { pintar(); renderer.domElement.toBlob((b) => descargar(b, `${nombreArchivo(estado.cfg)}.png`)); });
function camara(az, el, dist, alto = 450) {
  const a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el);
  controls.target.copy(V(0, 0, alto));
  camera.position.copy(V(Math.cos(a) * Math.cos(e) * dist, Math.sin(a) * Math.cos(e) * dist, alto + Math.sin(e) * dist));
  controls.update();
}
function encuadre() {
  usarCamara('persp');
  const e = envs[actual()]; camara(-35, 16, Math.max(e.L, e.W, 1500) * 1.2, e.H * 0.5);
}
$('#presentacion').addEventListener('click', () => {
  for (const id of ['#v-cotas', '#v-detalle', '#v-disco', '#v-rejilla', '#v-env', '#v-ejes']) $(id).checked = false;
  aplicarVisibilidad(); encuadre();
});
window.T50 = { exportarGLB, exportarSTL, setConfig, vista, envs, modelos, camara, estado };

$('#panel-toggle').addEventListener('click', () => { document.body.classList.toggle('panel-oculto'); setTimeout(tamano, 260); });
$('#panel').addEventListener('transitionend', tamano);

// ---------------------------------------------------------------------------
// Bucle
// ---------------------------------------------------------------------------
function pintar() { if (chk('#v-ao')) composer.render(); else renderer.render(scene, camera); }
const reloj = new THREE.Timer();
function animar() {
  reloj.update(); const dt = reloj.getDelta();
  if (estado.girar && estado.cfg === 'A' && modelos[actual()]) {
    modelos[actual()].traverse((o) => { if (o.userData.giro) o.rotation.y += o.userData.giro * dt * 6; });
  }
  controls.update();
  pintar();
  labels.render(scene, camera);
  requestAnimationFrame(animar);
}

if (window.innerWidth < 760) document.body.classList.add('panel-oculto');
tamano();
pintarMedidas();
animar();
{
  const h = location.hash;
  const ini = (h.match(/config=([ABC])/) || [])[1] || 'A';
  let mod = (h.match(/modelo=(\w+)/) || [])[1] || 'serie';
  if (!MODELOS[mod] || MODELOS[mod].pendiente) mod = 'serie';
  estado.mod = mod;
  setConfig(ini, mod).then(() => { encuadre(); document.body.classList.add('listo'); });
}
