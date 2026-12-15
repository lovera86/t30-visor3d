// Modelo paramétrico del dron agrícola custom (base DJI Agras T50, cuadricóptero coaxial)
// con soportes portatepes de sedum en lugar de tren de aterrizaje. Versión de aspecto realista.
// Unidades: milímetros. Coordenadas "de plano": X = largo (proa +X), Y = ancho, Z = altura.
// three.js usa Y hacia arriba, así que todo pasa por V(x, y, z) -> (x, z, -y).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

export const V = (x, y, z) => new THREE.Vector3(x, z, -y);
export const fromThree = (v) => ({ x: v.x, y: -v.z, z: v.y });

// ---------------------------------------------------------------------------
// Parámetros
// ---------------------------------------------------------------------------
export const P = {
  // Hélice: SUPUESTO 38" (Ø965). Es la que permite cumplir a la vez las envolventes A y B.
  helice: 965.2,
  // Ejes de rotor (x, y): M1 proa-izq, M2 popa-izq, M3 popa-dcha, M4 proa-dcha
  rotores: [[946.5, 860], [-946.5, 860], [-946.5, -860], [946.5, -860]],
  zBrazo: 570,
  zPalaSup: 711, zPalaInf: 428,
  motor: { r: 55 },
  // Góndola: desde -220 (hacia el cuerpo) hasta +20 (hacia fuera) respecto al eje; ancho ajustado a la envolvente B
  gondola: { atras: 220, delante: 21, ancho: 191, z0: 500, z1: 640 },
  // Barriga (base inferior del fuselaje) propuesta por el proyecto: 857 × 670
  barriga: { L: 857, W: 670, z: 250, e: 20 },
  // Soportes portatepes (sustituyen al tren): verticales, dentro de la barriga
  soporte: { patin: 800, via: 600, r: 15, patasX: 350 },
  tepe: { L: 500, W: 500, e: 80 },
  bandeja: { L: 530, W: 530, e: 10, z: 40, borde: 20 },
};

export const CONFIGS = {
  A: { id: 'A', nombre: 'Brazos y palas desplegados', dims: [2858, 2685, 790] },
  B: { id: 'B', nombre: 'Brazos desplegados, palas plegadas', dims: [2030, 1866, 790] },
  C: { id: 'C', nombre: 'Brazos plegados (transporte)', dims: [1170, 670, 857] },
};

// ---------------------------------------------------------------------------
// Texturas procedurales (sin archivos externos)
// ---------------------------------------------------------------------------
let semilla = 7;
const rnd = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);

function lienzo(n, pintar, rep = [1, 1]) {
  const c = document.createElement('canvas'); c.width = c.height = n;
  pintar(c.getContext('2d'), n);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}
const texCarbono = lienzo(128, (g, n) => {
  const s = 8;
  for (let i = 0; i < n / s; i++) for (let j = 0; j < n / s; j++) {
    const k = ((i + j) >> 1) % 2 === 0;
    const grd = g.createLinearGradient(i * s, j * s, (i + 1) * s, (j + 1) * s);
    grd.addColorStop(0, k ? '#2a2d31' : '#16181b'); grd.addColorStop(1, k ? '#1c1e21' : '#26292d');
    g.fillStyle = grd; g.fillRect(i * s, j * s, s, s);
  }
}, [3, 12]);
const texSustrato = lienzo(256, (g, n) => {
  g.fillStyle = '#5a3e27'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 2500; i++) {
    const v = 50 + rnd() * 60; g.fillStyle = `rgb(${v + 30},${v * 0.75},${v * 0.45})`;
    g.fillRect(rnd() * n, rnd() * n, 1 + rnd() * 3, 1 + rnd() * 3);
  }
}, [2, 1]);
const texSedum = lienzo(256, (g, n) => {
  g.fillStyle = '#4f7a2a'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 1800; i++) {
    const h = 75 + rnd() * 40, l = 25 + rnd() * 25;
    g.fillStyle = `hsl(${rnd() < 0.12 ? 10 + rnd() * 25 : h},${45 + rnd() * 30}%,${l}%)`;
    g.beginPath(); g.arc(rnd() * n, rnd() * n, 1.5 + rnd() * 4, 0, 7); g.fill();
  }
}, [1, 1]);
const texPerforada = lienzo(128, (g, n) => {
  g.fillStyle = '#3d434b'; g.fillRect(0, 0, n, n);
  g.fillStyle = '#15181c';
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { g.beginPath(); g.arc(i * 16 + 8, j * 16 + 8, 4.5, 0, 7); g.fill(); }
}, [6, 6]);
const texCepillado = lienzo(256, (g, n) => {
  g.fillStyle = '#808080'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 900; i++) { const v = 100 + rnd() * 80; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(0, rnd() * n, n, 1); }
}, [1, 6]);
texCepillado.colorSpace = THREE.NoColorSpace;

// ---------------------------------------------------------------------------
// Materiales (PBR)
// ---------------------------------------------------------------------------
const phys = (o) => new THREE.MeshPhysicalMaterial(o);
const M = {
  gris: phys({ color: 0x7c8085, roughness: 0.5, metalness: 0, clearcoat: 0.2, clearcoatRoughness: 0.45 }),
  grisClaro: phys({ color: 0xc2c5c8, roughness: 0.42, clearcoat: 0.3 }),
  deposito: phys({ color: 0xe9ebed, roughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.25 }),
  negro: phys({ color: 0x1b1d20, roughness: 0.5, metalness: 0.1, clearcoat: 0.25, clearcoatRoughness: 0.5 }),
  negroMate: new THREE.MeshStandardMaterial({ color: 0x111214, roughness: 0.85 }),
  carbono: phys({ color: 0xffffff, map: texCarbono, roughness: 0.3, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.08 }),
  motor: phys({ color: 0x2b2e33, roughness: 0.28, metalness: 0.85 }),
  estator: new THREE.MeshStandardMaterial({ color: 0x3a3d42, roughness: 0.4, metalness: 0.8 }),
  pala: phys({ color: 0x1c1e21, roughness: 0.42, clearcoat: 0.3, side: THREE.DoubleSide }),
  punta: phys({ color: 0xf26b1d, roughness: 0.4, side: THREE.DoubleSide }),
  cristal: phys({ color: 0x050608, roughness: 0.05, metalness: 0.2, clearcoat: 1 }),
  aro: new THREE.MeshStandardMaterial({ color: 0x9aa0a6, roughness: 0.25, metalness: 1 }),
  led: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xeaf2ff, emissiveIntensity: 2 }),
  ledRojo: new THREE.MeshStandardMaterial({ color: 0xff3020, emissive: 0xff2010, emissiveIntensity: 2.5 }),
  ledVerde: new THREE.MeshStandardMaterial({ color: 0x30ff60, emissive: 0x10ff40, emissiveIntensity: 2.5 }),
  amarillo: phys({ color: 0xf2c200, roughness: 0.4, clearcoat: 0.5 }),
  soporte: phys({ color: 0xcdd2d7, metalness: 1, roughness: 0.3, roughnessMap: texCepillado }),
  nylon: new THREE.MeshStandardMaterial({ color: 0x18191b, roughness: 0.7 }),
  bandeja: new THREE.MeshStandardMaterial({ color: 0xffffff, map: texPerforada, roughness: 0.55, metalness: 0.6 }),
  sustrato: new THREE.MeshStandardMaterial({ color: 0xffffff, map: texSustrato, roughness: 1 }),
  sedum: new THREE.MeshStandardMaterial({ color: 0xffffff, map: texSedum, roughness: 0.85 }),
  roseta: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.6, flatShading: true }),
  manguera: phys({ color: 0x3fb6c8, roughness: 0.3, clearcoat: 0.6 }),
  disco: new THREE.MeshBasicMaterial({ color: 0x4da3ff, transparent: true, opacity: 0.08, side: THREE.DoubleSide, depthWrite: false }),
};
export const MATERIALES = M;

// ---------------------------------------------------------------------------
// Primitivas en coordenadas de plano
// ---------------------------------------------------------------------------
function tag(mesh, nombre, grupo, info = '') {
  mesh.name = nombre;
  mesh.userData = { ...mesh.userData, nombre, grupo, info };
  mesh.castShadow = true; mesh.receiveShadow = true;
  return mesh;
}
function caja(nombre, grupo, c, s, mat, radio = 0, info = '', rotZ = 0, seg = 4) {
  const g = radio > 0 ? new RoundedBoxGeometry(s[0], s[2], s[1], seg, radio) : new THREE.BoxGeometry(s[0], s[2], s[1]);
  const m = new THREE.Mesh(g, mat); m.position.copy(V(...c)); m.rotation.y = rotZ;
  return tag(m, nombre, grupo, info);
}
function tubo(nombre, grupo, a, b, r, mat, info = '', seg = 28) {
  const A = V(...a), B = V(...b);
  const g = new THREE.CylinderGeometry(r, r, A.distanceTo(B), seg);
  const m = new THREE.Mesh(g, mat);
  m.position.copy(A).add(B).multiplyScalar(0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
  return tag(m, nombre, grupo, info);
}
function esfera(nombre, grupo, c, r, mat) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 32, 20), mat); m.position.copy(V(...c));
  return tag(m, nombre, grupo);
}
function torno(nombre, grupo, c, perfil, mat, info = '', seg = 48) {
  const m = new THREE.Mesh(new THREE.LatheGeometry(perfil.map(([r, h]) => new THREE.Vector2(r, h)), seg), mat);
  m.position.copy(V(...c));
  return tag(m, nombre, grupo, info);
}
function manguera(nombre, grupo, pts, r, mat) {
  const curva = new THREE.CatmullRomCurve3(pts.map((p) => V(...p)));
  return tag(new THREE.Mesh(new THREE.TubeGeometry(curva, 40, r, 10), mat), nombre, grupo);
}

// Pala con perfil aerodinámico, cuerda variable y torsión. Eje a lo largo de +u (three X),
// horizontal. Se generan dos tramos: cuerpo (negro) y punta (naranja).
function geomPala(u0, u1, t0, t1) {
  const N = 28, Mp = 18, pos = [], idx = [];
  const cuerda = (t) => (t < 0.22 ? 42 + 50 * (t / 0.22) : 92 - 58 * Math.pow((t - 0.22) / 0.78, 1.15));
  const torsion = (t) => THREE.MathUtils.degToRad(24 - 17 * t);
  for (let i = 0; i <= N; i++) {
    const t = t0 + (t1 - t0) * (i / N), u = u0 + (u1 - u0) * t, c = cuerda(t), th = torsion(t);
    const tk = c * (0.16 - 0.08 * t);
    for (let j = 0; j < Mp; j++) {
      const a = (j / Mp) * Math.PI * 2, xx = (1 - Math.cos(a)) / 2; // 0..1 a lo largo de la cuerda
      const yt = 5 * tk / c * (0.2969 * Math.sqrt(xx) - 0.126 * xx - 0.3516 * xx * xx + 0.2843 * xx ** 3 - 0.1015 * xx ** 4) * c;
      const cam = 0.035 * c * 4 * xx * (1 - xx);
      const yy = (Math.sin(a) >= 0 ? yt : -yt) + cam, cx = (xx - 0.35) * c;
      pos.push(u, cx * Math.sin(th) + yy * Math.cos(th), cx * Math.cos(th) - yy * Math.sin(th));
    }
  }
  for (let i = 0; i < N; i++) for (let j = 0; j < Mp; j++) {
    const a = i * Mp + j, b = i * Mp + ((j + 1) % Mp), c2 = a + Mp, d = b + Mp;
    idx.push(a, c2, b, b, c2, d);
  }
  for (const [k, inv] of [[0, true], [N, false]]) { // tapas
    const base = k * Mp, ci = pos.length / 3;
    let sx = 0, sy = 0, sz = 0;
    for (let j = 0; j < Mp; j++) { sx += pos[(base + j) * 3]; sy += pos[(base + j) * 3 + 1]; sz += pos[(base + j) * 3 + 2]; }
    pos.push(sx / Mp, sy / Mp, sz / Mp);
    for (let j = 0; j < Mp; j++) { const a = base + j, b = base + ((j + 1) % Mp); inv ? idx.push(ci, b, a) : idx.push(ci, a, b); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx); g.computeVertexNormals();
  return g;
}
const GP = {};
function palaMesh(nombre, u0, u1, info) {
  const key = `${u0}|${u1}`;
  if (!GP[key]) GP[key] = [geomPala(u0, u1, 0, 0.93), geomPala(u0, u1, 0.93, 1)];
  const g = new THREE.Group(); g.name = nombre;
  g.add(tag(new THREE.Mesh(GP[key][0], M.pala), nombre, 'Hélices', info));
  g.add(tag(new THREE.Mesh(GP[key][1], M.punta), nombre, 'Hélices', info));
  return g;
}


// Carcasa curva: planta rectangular con esquinas redondeadas (delante rf, detrás rr), extruida en
// altura con bisel grande y deformada con funciones de ancho sy(t) y largo sx(t, delante) según la altura.
const suave = (a) => a * a * (3 - 2 * a);
function casco(nombre, grupo, o, mat, info = '') {
  const { x0, x1, w, z0, z1, rf, rr, bev, sy, sx, cx } = o;
  const bs = bev * 0.9, xa = x0 + bs, xb = x1 - bs, ya = w / 2 - bs, f = rf - bs * 0.5, r = rr - bs * 0.5;
  const s = new THREE.Shape();
  s.moveTo(xa + r, -ya); s.lineTo(xb - f, -ya); s.absarc(xb - f, -ya + f, f, -Math.PI / 2, 0);
  s.lineTo(xb, ya - f); s.absarc(xb - f, ya - f, f, 0, Math.PI / 2);
  s.lineTo(xa + r, ya); s.absarc(xa + r, ya - r, r, Math.PI / 2, Math.PI);
  s.lineTo(xa, -ya + r); s.absarc(xa + r, -ya + r, r, Math.PI, Math.PI * 1.5);
  let g = new THREE.ExtrudeGeometry(s, { depth: z1 - z0 - 2 * bev, steps: 16, bevelEnabled: true, bevelThickness: bev, bevelSize: bs, bevelSegments: 10, curveSegments: 24 });
  g.rotateX(-Math.PI / 2); g.translate(0, z0 + bev, 0);
  g.deleteAttribute('uv'); g.deleteAttribute('normal');
  g = mergeVertices(g, 0.01);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const X = p.getX(i), Y = p.getY(i), t = THREE.MathUtils.clamp((Y - z0) / (z1 - z0), 0, 1);
    p.setZ(i, p.getZ(i) * sy(t));
    p.setX(i, cx + (X - cx) * sx(t, X > cx));
  }
  g.computeVertexNormals();
  return tag(new THREE.Mesh(g, mat), nombre, grupo, info);
}
// perfiles de las carcasas
const syFrontal = (t) => (t < 0.55 ? 0.7 + 0.3 * suave(t / 0.55) : t > 0.82 ? 1 - 0.07 * suave((t - 0.82) / 0.18) : 1);
const sxFrontal = (t, del) => (!del ? 1 : t < 0.5 ? 0.8 + 0.2 * suave(t / 0.5) : t > 0.86 ? 1 - 0.1 * suave((t - 0.86) / 0.14) : 1);
const syTanque = (t) => (t < 0.35 ? 0.86 + 0.14 * suave(t / 0.35) : t > 0.7 ? 1 - 0.09 * suave((t - 0.7) / 0.3) : 1);
const sxTanque = (t) => (t < 0.35 ? 0.92 + 0.08 * suave(t / 0.35) : t > 0.75 ? 1 - 0.05 * suave((t - 0.75) / 0.25) : 1);

// ---------------------------------------------------------------------------
// Fuselaje
// ---------------------------------------------------------------------------
function fuselaje(root) {
  const g = new THREE.Group(); g.name = 'Fuselaje'; root.add(g);
  const B = P.barriga, F = 'Fuselaje';
  g.add(caja('Barriga (base inferior)', F, [0, 0, B.z + B.e / 2], [B.L, B.W, B.e], M.negro, 6,
    `Base inferior del fuselaje ${B.L} × ${B.W} mm. Aquí se anclan los soportes portatepes.`));
  g.add(casco('Bahía inferior', F, { x0: -340, x1: 300, w: 470, z0: 268, z1: 360, rf: 90, rr: 60, bev: 28, cx: -20,
    sy: (t) => 0.84 + 0.16 * suave(t), sx: (t) => 0.92 + 0.08 * suave(t) }, M.negro, 'Bomba, caudalímetro y electrónica de pulverización'));
  // tornillería de la barriga
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) g.add(tubo('Tornillo', F, [sx * 400, sy * 305, B.z + B.e], [sx * 400, sy * 305, B.z + B.e + 4], 7, M.aro));

  // depósito blanco con nervios moldeados y tapa roscada
  g.add(casco('Depósito', F, { x0: -385, x1: 135, w: 510, z0: 345, z1: 765, rf: 150, rr: 150, bev: 70, cx: -125, sy: syTanque, sx: sxTanque },
    M.deposito, 'Depósito de líquido (40 L en el T50 de serie)'));
  g.add(casco('Asa del depósito', F, { x0: -300, x1: 60, w: 300, z0: 742, z1: 772, rf: 60, rr: 60, bev: 12, cx: -120, sy: () => 1, sx: () => 1 }, M.grisClaro));
  g.add(torno('Tapa del depósito', F, [-150, 0, 758], [[0, 0], [72, 0], [72, 6], [66, 10], [66, 24], [60, 28], [0, 28]], M.grisClaro, 'Boca de llenado'));
  for (let k = 0; k < 24; k++) {
    const a = (k / 24) * Math.PI * 2;
    g.add(caja('Moleteado tapa', F, [-150 + Math.cos(a) * 66, Math.sin(a) * 66, 775], [6, 6, 12], M.grisClaro, 0, '', -a));
  }

  // módulo frontal gris con carcasa curva (más estrecho abajo, frente inclinado)
  const FM = { x0: 135, x1: 425, w: 520, z0: 298, z1: 638, rf: 120, rr: 30, bev: 40, cx: 135, sy: syFrontal, sx: sxFrontal };
  g.add(casco('Módulo frontal', F, FM, M.gris, 'Aviónica, visión binocular y radar frontal'));
  const frente = (z) => FM.cx + (FM.x1 - FM.cx) * sxFrontal((z - FM.z0) / (FM.z1 - FM.z0), true);
  const zo = 565, xf = frente(zo);
  g.add(casco('Franja de visión', F, { x0: xf - 60, x1: xf + 8, w: 340, z0: zo - 36, z1: zo + 36, rf: 30, rr: 10, bev: 12, cx: xf, sy: () => 1, sx: () => 1 }, M.cristal, 'Franja frontal con visión binocular'));
  for (const sy of [1, -1]) {
    for (const k of [1, -1]) {
      g.add(tubo('Lente', F, [xf + 4, sy * 110 + k * 27, zo], [xf + 10, sy * 110 + k * 27, zo], 15, M.aro));
      g.add(tubo('Lente', F, [xf + 5, sy * 110 + k * 27, zo], [xf + 11, sy * 110 + k * 27, zo], 10.5, M.cristal));
    }
    g.add(caja('LED frontal', F, [xf + 9, sy * 110, zo], [3, 10, 20], M.led));
    const zr = 420, yr = 260 * syFrontal((zr - FM.z0) / (FM.z1 - FM.z0)) - 3;
    g.add(caja('Rejilla lateral', F, [280, sy * yr, zr], [130, 6, 50], M.negroMate, 3));
  }
  // radar omnidireccional superior
  g.add(torno('Radar superior', F, [290, 0, 640], [[0, 0], [70, 0], [70, 10], [62, 18], [62, 140], [56, 148], [36, 150], [0, 150]], M.grisClaro, 'Radar omnidireccional (Ø124)'));
  g.add(tubo('Ventana radar', F, [290, 0, 735], [290, 0, 765], 62.6, M.cristal));
  // batería trasera con asa
  g.add(caja('Batería', F, [-400, 0, 500], [56, 380, 300], M.negro, 14, 'Batería inteligente (posición trasera)'));
  g.add(manguera('Asa batería', F, [[-428, -120, 600], [-445, -110, 640], [-445, 110, 640], [-428, 120, 600]], 9, M.negroMate));
  g.add(caja('Indicador batería', F, [-428.5, 0, 420], [3, 120, 14], M.ledVerde));
  // bastidor central de carbono y cámara FPV
  g.add(caja('Marco central', F, [0, 0, P.zBrazo], [700, 560, 60], M.carbono, 10, 'Bastidor de carbono donde se anclan los brazos'));
  g.add(caja('Soporte cámara', F, [360, 0, 330], [80, 100, 40], M.negro, 10));
  g.add(esfera('Cámara FPV', F, [362, 0, 296], 34, M.negro));
  g.add(tubo('Objetivo FPV', F, [385, 0, 296], [398, 0, 296], 14, M.cristal));
}

// ---------------------------------------------------------------------------
// Soportes portatepes
// ---------------------------------------------------------------------------
function soportes(root) {
  const S = P.soporte, Bz = P.barriga.z, grupo = 'Soportes portatepes';
  const g = new THREE.Group(); g.name = grupo; root.add(g);
  const y = S.via / 2, r = S.r;
  for (const s of [1, -1]) {
    const lado = s > 0 ? 'izquierdo' : 'derecho';
    g.add(tubo(`Patín ${lado}`, grupo, [-S.patin / 2 + r, s * y, r], [S.patin / 2 - r, s * y, r], r, M.soporte,
      `Patín de ${S.patin} mm, aluminio Ø30 (barriga ${P.barriga.L} mm)`));
    for (const x of [S.patin / 2 - r, -S.patin / 2 + r]) g.add(esfera('Tapón patín', grupo, [x, s * y, r], r, M.nylon));
    for (const sx of [1, -1]) {
      g.add(tubo(`Pata vertical ${sx > 0 ? 'delantera' : 'trasera'} ${lado}`, grupo, [sx * S.patasX, s * y, r], [sx * S.patasX, s * y, Bz], r, M.soporte,
        `Pata a 90° de la barriga · longitud ${Bz - r} mm`));
      g.add(tubo('Racor en T', grupo, [sx * S.patasX - 28, s * y, r + 4], [sx * S.patasX + 28, s * y, r + 4], r + 4, M.nylon, 'Racor pata–patín'));
      g.add(tubo('Racor en T', grupo, [sx * S.patasX, s * y, r], [sx * S.patasX, s * y, r + 40], r + 4, M.nylon));
      g.add(caja('Brida de anclaje', grupo, [sx * S.patasX, s * y, Bz - 9], [64, 54, 18], M.nylon, 3, 'Anclaje a la barriga'));
      g.add(tubo('Racor larguero', grupo, [sx * S.patasX, s * y, Bz - 52], [sx * S.patasX, s * y, Bz - 8], r + 4, M.nylon));
    }
    g.add(tubo(`Larguero ${lado}`, grupo, [-S.patasX, s * y, Bz - 30], [S.patasX, s * y, Bz - 30], 10, M.soporte, 'Larguero de rigidez'));
  }
  for (const x of [-180, 180]) {
    g.add(tubo('Travesaño bandeja', grupo, [x, -y, P.bandeja.z - 8], [x, y, P.bandeja.z - 8], 12, M.soporte, `Travesaño de ${S.via} mm entre patines`));
  }
  const Bd = P.bandeja, zb = Bd.z + Bd.e / 2;
  g.add(caja('Bandeja portatepes', grupo, [0, 0, zb], [Bd.L, Bd.W, Bd.e], M.bandeja, 2,
    `Bandeja perforada ${Bd.L} × ${Bd.W} mm para tepe de ${P.tepe.L} × ${P.tepe.W}`));
  for (const s of [1, -1]) {
    g.add(caja('Borde bandeja', grupo, [s * (Bd.L / 2 - 4), 0, Bd.z + Bd.e + Bd.borde / 2], [8, Bd.W, Bd.borde], M.soporte, 2));
    g.add(caja('Borde bandeja', grupo, [0, s * (Bd.W / 2 - 4), Bd.z + Bd.e + Bd.borde / 2], [Bd.L - 16, 8, Bd.borde], M.soporte, 2));
  }
  // tepe de sedum con plantas
  const T = P.tepe, z0 = Bd.z + Bd.e;
  const c = new THREE.Group(); c.name = 'Tepe de sedum'; c.userData.esCarga = true; root.add(c);
  c.add(caja('Tepe de sedum · sustrato', 'Carga', [0, 0, z0 + T.e * 0.3], [T.L, T.W, T.e * 0.6], M.sustrato, 4, `Tepe ${T.L} × ${T.W} mm (espesor supuesto ${T.e} mm)`));
  c.add(caja('Tepe de sedum · vegetación', 'Carga', [0, 0, z0 + T.e * 0.62], [T.L - 4, T.W - 4, 8], M.sedum, 3, 'Capa de sedum'));
  const n = 900, ros = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), M.roseta, n);
  const mt = new THREE.Matrix4(), q = new THREE.Quaternion(), col = new THREE.Color();
  semilla = 11;
  for (let i = 0; i < n; i++) {
    const rr = 7 + rnd() * 11, x = (rnd() - 0.5) * (T.L - 2 * rr), yy = (rnd() - 0.5) * (T.W - 2 * rr);
    const h = rr * (0.45 + rnd() * 0.35), zc = z0 + T.e * 0.66 + h * 0.5;
    q.setFromEuler(new THREE.Euler(0, rnd() * 6.3, 0));
    mt.compose(V(x, yy, Math.min(zc, z0 + T.e - h * 0.5)), q, new THREE.Vector3(rr, h, rr));
    ros.setMatrixAt(i, mt);
    const rojo = rnd() < 0.14;
    col.setHSL(rojo ? 0.02 + rnd() * 0.05 : 0.2 + rnd() * 0.1, 0.45 + rnd() * 0.3, rojo ? 0.32 : 0.28 + rnd() * 0.18);
    ros.setColorAt(i, col);
  }
  tag(ros, 'Tepe de sedum · plantas', 'Carga', 'Rosetas de sedum');
  c.add(ros);
}

// ---------------------------------------------------------------------------
// Brazos, góndolas, motores coaxiales y hélices
// ---------------------------------------------------------------------------
function anclaje(x, y) { return [Math.sign(x) * 350, Math.sign(y) * 280]; }

function motor(g, nombre, x, y, zBase, alto, hacia) {
  // campana de motor torneada con ranuras de ventilación; hacia = +1 (arriba) / -1 (abajo)
  const R = P.motor.r, perf = [[0, 0], [R - 6, 0], [R, 5], [R, alto - 10], [R - 8, alto], [26, alto], [26, alto + 6], [0, alto + 6]];
  const m = torno(nombre, 'Motores', [x, y, zBase], perf, M.motor, 'Motor sin escobillas (coaxial)', 56);
  if (hacia < 0) { m.scale.y = -1; m.position.copy(V(x, y, zBase)); }
  g.add(m);
  const ran = new THREE.InstancedMesh(new THREE.BoxGeometry(5, alto * 0.45, 3), M.negroMate, 20);
  const mt = new THREE.Matrix4(), q = new THREE.Quaternion();
  for (let k = 0; k < 20; k++) {
    const a = (k / 20) * Math.PI * 2;
    q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), -a);
    mt.compose(V(x + Math.cos(a) * (R - 2.6), y + Math.sin(a) * (R - 2.6), zBase + hacia * alto * 0.5), q, new THREE.Vector3(1, 1, 1));
    ran.setMatrixAt(k, mt);
  }
  g.add(tag(ran, nombre, 'Motores', 'Ranuras de ventilación'));
  g.add(tubo(`${nombre} · estator`, 'Motores', [x, y, zBase - hacia * 2], [x, y, zBase + hacia * 4], R - 4, M.estator));
}

function gondola(g, n, x, y, ang, delante) {
  const G = P.gondola, L = G.atras + G.delante, u = (G.delante - G.atras) / 2, h = G.z1 - G.z0;
  const p = new THREE.Group(); p.position.copy(V(x + Math.cos(ang) * u, y + Math.sin(ang) * u, (G.z0 + G.z1) / 2)); p.rotation.y = ang;
  g.add(p);
  const cuerpo = new THREE.Mesh(new RoundedBoxGeometry(L, h, G.ancho, 6, 26), M.negro);
  p.add(tag(cuerpo, `Góndola ${n}`, 'Brazos', 'Góndola con ESC y refrigeración'));
  for (const s of [1, -1]) for (let k = 0; k < 5; k++) {
    const v = new THREE.Mesh(new THREE.BoxGeometry(70, 6, 3), M.negroMate);
    v.position.set(-40 + k * 0, -30 + k * 14, s * (G.ancho / 2 - 1)); p.add(tag(v, `Rejilla góndola ${n}`, 'Brazos'));
  }
  const tira = new THREE.Mesh(new THREE.BoxGeometry(L - 40, 4, G.ancho - 30), M.gris);
  tira.position.set(0, h / 2 - 1, 0); p.add(tag(tira, `Tapa góndola ${n}`, 'Brazos'));
  const led = new THREE.Mesh(new THREE.BoxGeometry(4, 16, 40), delante ? M.ledRojo : M.ledVerde);
  led.position.set(L / 2 - 6, -h / 2 + 22, 0); p.add(tag(led, `Luz de navegación ${n}`, 'Brazos'));
}

function rotorDesplegado(root, i, x, y, palas) {
  const n = `M${i + 1}`, ang = Math.atan2(y, x);
  const g = new THREE.Group(); g.name = `Rotor ${n}`; root.add(g);
  const [sx, sy] = anclaje(x, y), z = P.zBrazo, G = P.gondola;
  g.add(caja(`Bisagra brazo ${n}`, 'Brazos', [sx, sy, z], [110, 104, 76], M.negro, 16, 'Articulación de plegado', ang));
  g.add(tubo(`Brazo ${n}`, 'Brazos', [sx, sy, z], [x, y, z], 25, M.carbono, `Tubo de carbono Ø50 · ${Math.round(Math.hypot(x - sx, y - sy))} mm`, 36));
  const k = 0.17, ax = sx + (x - sx) * k, ay = sy + (y - sy) * k;
  g.add(tubo('Marca de bloqueo', 'Brazos', [ax, ay, z], [ax + (x - sx) * 0.02, ay + (y - sy) * 0.02, z], 26.5, M.amarillo, 'Marca de bloqueo del brazo'));
  const k2 = 0.6, bx = sx + (x - sx) * k2, by = sy + (y - sy) * k2;
  g.add(caja(`Abrazadera ${n}`, 'Brazos', [bx, by, z], [40, 64, 64], M.negro, 10, '', ang));
  gondola(g, n, x, y, ang, x > 0);
  motor(g, `Motor superior ${n}`, x, y, G.z1, 58, 1);
  motor(g, `Motor inferior ${n}`, x, y, G.z0, 58, -1);
  g.add(torno(`Buje superior ${n}`, 'Motores', [x, y, 704], [[0, 0], [30, 0], [30, 10], [22, 16], [0, 16]], M.aro));
  const bi = torno(`Buje inferior ${n}`, 'Motores', [x, y, 436], [[0, 0], [30, 0], [30, 10], [22, 16], [0, 16]], M.aro);
  bi.scale.y = -1; g.add(bi);
  if (x < 0) { // difusores centrífugos bajo los brazos traseros, fuera del disco inferior
    const d = P.helice / 2 + 50, px = x - Math.cos(ang) * d, py = y - Math.sin(ang) * d;
    g.add(tubo(`Difusor ${n}`, 'Pulverización', [px, py, z - 25], [px, py, 360], 18, M.negro, 'Difusor centrífugo'));
    g.add(tubo(`Motor difusor ${n}`, 'Pulverización', [px, py, 360], [px, py, 330], 26, M.motor));
    g.add(torno(`Disco difusor ${n}`, 'Pulverización', [px, py, 300], [[0, 0], [46, 0], [46, 4], [30, 28], [0, 28]], M.grisClaro, 'Disco atomizador'));
    for (let k3 = 0; k3 < 12; k3++) {
      const a = (k3 / 12) * Math.PI * 2;
      g.add(caja('Aleta difusor', 'Pulverización', [px + Math.cos(a) * 36, py + Math.sin(a) * 36, 306], [20, 2, 10], M.grisClaro, 0, '', -a));
    }
    g.add(manguera(`Manguera ${n}`, 'Pulverización', [[px - Math.cos(ang) * 120, py - Math.sin(ang) * 120, z - 22], [px - Math.cos(ang) * 40, py - Math.sin(ang) * 40, z - 60], [px + 22, py, 420], [px + 20, py, 365]], 6, M.manguera));
  }
  for (const [nivel, zp] of [['superior', P.zPalaSup], ['inferior', P.zPalaInf]]) {
    const h = new THREE.Group(); h.name = `Hélice ${nivel} ${n}`; h.position.copy(V(x, y, zp));
    h.userData.giro = (i % 2 ? 1 : -1) * (nivel === 'superior' ? 1 : -1);
    g.add(h);
    if (palas === 'desplegadas') {
      for (const kk of [0, 1]) {
        const m = palaMesh(`Pala ${nivel} ${n}`, 32, P.helice / 2, 'Hélice plegable 38" (Ø965 mm) · supuesto');
        m.rotation.y = ang + Math.PI / 2 + kk * Math.PI + 0.7 * i + (nivel === 'inferior' ? 0.9 : 0);
        if (nivel === 'inferior') m.scale.y = -1;
        h.add(m);
      }
      const dsc = tag(new THREE.Mesh(new THREE.CircleGeometry(P.helice / 2, 96), M.disco), `Barrido hélice ${nivel} ${n}`, 'Barrido', 'Disco barrido Ø965 mm');
      dsc.rotation.x = -Math.PI / 2; dsc.userData.esDisco = true; dsc.castShadow = false;
      h.add(dsc);
    } else {
      for (const s of [1, -1]) {
        const m = palaMesh(`Pala plegada ${nivel} ${n}`, -15, P.helice / 2 - 15, 'Pala plegada sobre el brazo');
        m.rotation.y = ang + Math.PI;
        const dz = nivel === 'superior' ? (s > 0 ? 0 : -14) : (s > 0 ? 0 : 14);
        m.position.copy(V(-Math.sin(ang) * 24 * s, Math.cos(ang) * 24 * s, dz));
        if (nivel === 'inferior') m.scale.y = -1;
        h.add(m);
      }
    }
  }
}

function rotorPlegado(root, i, x, y) {
  // Transporte (SUPUESTO): brazo girado a vertical hacia arriba en la esquina del cuerpo
  const n = `M${i + 1}`;
  const g = new THREE.Group(); g.name = `Rotor ${n}`; root.add(g);
  const px = Math.sign(x) * 530, py = Math.sign(y) * 280;
  const [sx, sy] = anclaje(x, y);
  g.add(caja(`Bisagra brazo ${n}`, 'Brazos', [(sx + px) / 2, (sy + py) / 2, P.zBrazo], [Math.abs(px - sx) + 60, 90, 76], M.negro, 16, 'Articulación de plegado (transporte)'));
  g.add(tubo(`Brazo ${n}`, 'Brazos', [px, py, P.zBrazo - 40], [px, py, 650], 25, M.carbono, 'Brazo plegado en vertical', 36));
  g.add(caja(`Góndola ${n}`, 'Brazos', [px, py, 700], [110, 110, 120], M.negro, 22, 'Góndola (posición transporte)'));
  motor(g, `Motores ${n}`, px, py, 760, 91, 1);
  for (const s of [1, -1]) {
    const m = palaMesh(`Pala plegada ${n}`, 0, 470, 'Palas plegadas colgando junto al brazo');
    m.rotation.z = -Math.PI / 2;
    if (py < 0) m.scale.z = -1;
    m.position.copy(V(px + s * 30, py, 790));
    g.add(m);
  }
}

export function construirModelo(cfg) {
  const root = new THREE.Group();
  root.name = `T50 custom · Config ${cfg}`;
  fuselaje(root);
  soportes(root);
  P.rotores.forEach(([x, y], i) => {
    if (cfg === 'C') rotorPlegado(root, i, x, y);
    else rotorDesplegado(root, i, x, y, cfg === 'A' ? 'desplegadas' : 'plegadas');
  });
  return root;
}

export function envolvente(obj) {
  obj.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(obj, true);
  const lo = fromThree(b.min), hi = fromThree(b.max);
  return {
    min: { x: b.min.x, y: Math.min(lo.y, hi.y), z: b.min.y },
    max: { x: b.max.x, y: Math.max(lo.y, hi.y), z: b.max.y },
    L: b.max.x - b.min.x, W: b.max.z - b.min.z, H: b.max.y - b.min.y,
  };
}
