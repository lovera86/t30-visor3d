// Modelo paramétrico del dron agrícola custom (base DJI Agras T50, cuadricóptero coaxial)
// con soportes portatepes de sedum en lugar de tren de aterrizaje.
// Unidades: milímetros. Coordenadas "de plano": X = largo (proa +X), Y = ancho, Z = altura.
// three.js usa Y hacia arriba, así que todo pasa por V(x, y, z) -> (x, z, -y).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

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
  zPalaSup: 711, zPalaInf: 428, palaE: 12,
  motor: { r: 55 },
  // Góndola: desde -220 (hacia el cuerpo) hasta +20 (hacia fuera) respecto al eje, ancho 178 (ajustado a la envolvente B)
  gondola: { atras: 220, delante: 20, ancho: 178, z0: 500, z1: 640 },
  // Barriga (base inferior del fuselaje) propuesta por el proyecto: 857 × 670
  barriga: { L: 857, W: 670, z: 250, e: 20 },
  // Soportes portatepes (sustituyen al tren): verticales, dentro de la barriga
  soporte: { patin: 800, via: 600, r: 15, patasX: 350 },
  // Tepe de sedum
  tepe: { L: 500, W: 500, e: 80 },
  bandeja: { L: 530, W: 530, e: 10, z: 40, borde: 20 },
};

export const CONFIGS = {
  A: { id: 'A', nombre: 'Brazos y palas desplegados', dims: [2858, 2685, 790] },
  B: { id: 'B', nombre: 'Brazos desplegados, palas plegadas', dims: [2030, 1866, 790] },
  C: { id: 'C', nombre: 'Brazos plegados (transporte)', dims: [1170, 670, 857] },
};

// ---------------------------------------------------------------------------
// Materiales
// ---------------------------------------------------------------------------
const M = {
  gris: new THREE.MeshStandardMaterial({ color: 0xc4c7c9, roughness: 0.55, metalness: 0.1 }),
  deposito: new THREE.MeshStandardMaterial({ color: 0xf3f4f5, roughness: 0.35, transparent: true, opacity: 0.92 }),
  negro: new THREE.MeshStandardMaterial({ color: 0x1d1f23, roughness: 0.45, metalness: 0.2 }),
  carbono: new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.35, metalness: 0.3 }),
  motor: new THREE.MeshStandardMaterial({ color: 0x2c3036, roughness: 0.3, metalness: 0.75 }),
  pala: new THREE.MeshStandardMaterial({ color: 0x24272b, roughness: 0.5, side: THREE.DoubleSide }),
  ojo: new THREE.MeshStandardMaterial({ color: 0x0d0e10, roughness: 0.2, metalness: 0.4 }),
  led: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xdfe8ff, emissiveIntensity: 0.8 }),
  soporte: new THREE.MeshStandardMaterial({ color: 0x9aa3ad, roughness: 0.35, metalness: 0.65 }),
  bandeja: new THREE.MeshStandardMaterial({ color: 0x5b6470, roughness: 0.5, metalness: 0.4 }),
  sedum: new THREE.MeshStandardMaterial({ color: 0x6f9a3a, roughness: 0.9 }),
  sustrato: new THREE.MeshStandardMaterial({ color: 0x6b4a2f, roughness: 0.95 }),
  manguera: new THREE.MeshStandardMaterial({ color: 0x47b8c9, roughness: 0.4 }),
  disco: new THREE.MeshBasicMaterial({ color: 0x4da3ff, transparent: true, opacity: 0.10, side: THREE.DoubleSide, depthWrite: false }),
};
export const MATERIALES = M;

// ---------------------------------------------------------------------------
// Primitivas en coordenadas de plano
// ---------------------------------------------------------------------------
function tag(mesh, nombre, grupo, info = '') {
  mesh.name = nombre;
  mesh.userData = { nombre, grupo, info };
  mesh.castShadow = true; mesh.receiveShadow = true;
  return mesh;
}
function caja(nombre, grupo, c, s, mat, radio = 0, info = '', rotZ = 0) {
  const g = radio > 0 ? new RoundedBoxGeometry(s[0], s[2], s[1], 4, radio) : new THREE.BoxGeometry(s[0], s[2], s[1]);
  const m = new THREE.Mesh(g, mat); m.position.copy(V(...c)); m.rotation.y = rotZ;
  return tag(m, nombre, grupo, info);
}
function tubo(nombre, grupo, a, b, r, mat, info = '', seg = 24) {
  const A = V(...a), B = V(...b);
  const g = new THREE.CylinderGeometry(r, r, A.distanceTo(B), seg);
  const m = new THREE.Mesh(g, mat);
  m.position.copy(A).add(B).multiplyScalar(0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
  return tag(m, nombre, grupo, info);
}
function esfera(nombre, grupo, c, r, mat) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16), mat); m.position.copy(V(...c));
  return tag(m, nombre, grupo);
}
// Pala en planta a lo largo de +u (de u0 a u1), espesor e, horizontal
function geomPala(u0, u1, e) {
  const L = u1 - u0;
  const cuerda = (t) => 34 + 46 * Math.sin(Math.PI * Math.min(1, t * 1.25)) * (1 - 0.45 * t);
  const s = new THREE.Shape(), N = 24, top = [], bot = [];
  for (let i = 0; i <= N; i++) {
    const t = i / N, u = u0 + L * t, c = i === N ? 16 : cuerda(t);
    top.push([u, c * 0.42]); bot.push([u, -c * 0.58]);
  }
  s.moveTo(...bot[0]); bot.forEach((p) => s.lineTo(...p));
  for (let i = top.length - 1; i >= 0; i--) s.lineTo(...top[i]);
  const g = new THREE.ExtrudeGeometry(s, { depth: e, bevelEnabled: false, curveSegments: 4 });
  g.rotateX(-Math.PI / 2); g.translate(0, -e / 2, 0);
  return g;
}

// ---------------------------------------------------------------------------
// Fuselaje (inspirado en el T50: módulo frontal gris con visión binocular,
// radar cilíndrico superior, depósito blanco detrás)
// ---------------------------------------------------------------------------
function fuselaje(root) {
  const g = new THREE.Group(); g.name = 'Fuselaje'; root.add(g);
  const B = P.barriga, F = 'Fuselaje';
  g.add(caja('Barriga (base inferior)', F, [0, 0, B.z + B.e / 2], [B.L, B.W, B.e], M.negro, 6,
    `Base inferior del fuselaje ${B.L} × ${B.W} mm. Aquí se anclan los soportes portatepes.`));
  g.add(caja('Bahía inferior', F, [-20, 0, 310], [640, 460, 80], M.negro, 14, 'Bomba, caudalímetro y electrónica de pulverización'));
  g.add(caja('Depósito', F, [-130, 0, 555], [500, 500, 410], M.deposito, 70, 'Depósito de líquido (40 L en el T50 de serie)'));
  g.add(tubo('Tapa del depósito', F, [-150, 0, 760], [-150, 0, 782], 70, M.gris, 'Boca de llenado'));
  g.add(caja('Módulo frontal', F, [285, 0, 470], [286, 520, 340], M.gris, 50, 'Aviónica, visión binocular y radar frontal'));
  for (const s of [1, -1]) {
    g.add(caja('Visión binocular', F, [428, s * 115, 560], [12, 90, 46], M.ojo, 5, 'Sistema de visión binocular frontal'));
    for (const k of [1, -1]) g.add(esfera('LED', F, [431, s * 115 + k * 22, 560], 9, M.led));
  }
  g.add(tubo('Radar superior', F, [290, 0, 640], [290, 0, 790], 62, M.gris, 'Radar omnidireccional (cilindro Ø124)', 40));
  g.add(caja('Batería', F, [-400, 0, 500], [56, 380, 300], M.negro, 12, 'Batería inteligente (posición trasera)'));
  g.add(caja('Marco central', F, [0, 0, P.zBrazo], [700, 560, 60], M.negro, 10, 'Bastidor donde se anclan los cuatro brazos'));
  g.add(esfera('Cámara FPV', F, [360, 0, 295], 38, M.ojo));
  g.add(caja('Soporte cámara', F, [360, 0, 330], [70, 90, 40], M.negro, 8));
}

// ---------------------------------------------------------------------------
// Soportes portatepes: dos bastidores laterales verticales (90° respecto a la
// barriga), patín y vía menores que la barriga, bandeja y tepe de 500 × 500
// ---------------------------------------------------------------------------
function soportes(root) {
  const S = P.soporte, Bz = P.barriga.z, grupo = 'Soportes portatepes';
  const g = new THREE.Group(); g.name = grupo; root.add(g);
  const y = S.via / 2, r = S.r;
  for (const s of [1, -1]) {
    const lado = s > 0 ? 'izquierdo' : 'derecho';
    g.add(tubo(`Patín ${lado}`, grupo, [-S.patin / 2 + r, s * y, r], [S.patin / 2 - r, s * y, r], r, M.soporte,
      `Patín de ${S.patin} mm (barriga ${P.barriga.L} mm)`));
    for (const x of [S.patin / 2 - r, -S.patin / 2 + r]) g.add(esfera('Tapón patín', grupo, [x, s * y, r], r, M.soporte));
    for (const sx of [1, -1]) {
      g.add(tubo(`Pata vertical ${sx > 0 ? 'delantera' : 'trasera'} ${lado}`, grupo, [sx * S.patasX, s * y, r], [sx * S.patasX, s * y, Bz], r, M.soporte,
        `Pata a 90° de la barriga · longitud ${Bz - r} mm`));
      g.add(caja('Brida de anclaje', grupo, [sx * S.patasX, s * y, Bz - 8], [60, 50, 16], M.negro, 3, 'Anclaje a la barriga'));
    }
    g.add(tubo(`Larguero ${lado}`, grupo, [-S.patasX, s * y, Bz - 30], [S.patasX, s * y, Bz - 30], 10, M.soporte, 'Larguero de rigidez'));
  }
  for (const x of [-180, 180]) {
    g.add(tubo('Travesaño bandeja', grupo, [x, -y, P.bandeja.z - 8], [x, y, P.bandeja.z - 8], 12, M.soporte, `Travesaño de ${S.via} mm entre patines`));
  }
  const Bd = P.bandeja, zb = Bd.z + Bd.e / 2;
  g.add(caja('Bandeja portatepes', grupo, [0, 0, zb], [Bd.L, Bd.W, Bd.e], M.bandeja, 2,
    `Bandeja ${Bd.L} × ${Bd.W} mm para tepe de ${P.tepe.L} × ${P.tepe.W}`));
  for (const s of [1, -1]) {
    g.add(caja('Borde bandeja', grupo, [s * (Bd.L / 2 - 4), 0, Bd.z + Bd.e + Bd.borde / 2], [8, Bd.W, Bd.borde], M.bandeja));
    g.add(caja('Borde bandeja', grupo, [0, s * (Bd.W / 2 - 4), Bd.z + Bd.e + Bd.borde / 2], [Bd.L - 16, 8, Bd.borde], M.bandeja));
  }
  const T = P.tepe, z0 = Bd.z + Bd.e;
  const c = new THREE.Group(); c.name = 'Tepe de sedum'; c.userData.esCarga = true; root.add(c);
  c.add(caja('Tepe de sedum · sustrato', 'Carga', [0, 0, z0 + T.e * 0.3], [T.L, T.W, T.e * 0.6], M.sustrato, 4, `Tepe ${T.L} × ${T.W} mm (espesor supuesto ${T.e} mm)`));
  c.add(caja('Tepe de sedum · vegetación', 'Carga', [0, 0, z0 + T.e * 0.8], [T.L - 6, T.W - 6, T.e * 0.4], M.sedum, 12, 'Capa de sedum'));
}

// ---------------------------------------------------------------------------
// Brazos y rotores coaxiales (2 hélices por brazo, como el T50)
// ---------------------------------------------------------------------------
function anclaje(x, y) { return [Math.sign(x) * 350, Math.sign(y) * 280]; }

function gondola(g, n, x, y, ang) {
  const G = P.gondola, u = (G.delante - G.atras) / 2;
  g.add(caja(`Góndola ${n}`, 'Brazos', [x + Math.cos(ang) * u, y + Math.sin(ang) * u, (G.z0 + G.z1) / 2],
    [G.atras + G.delante, G.ancho, G.z1 - G.z0], M.negro, 14, 'Góndola con ESC y refrigeración', ang));
}

function rotorDesplegado(root, i, x, y, palas) {
  const n = `M${i + 1}`, ang = Math.atan2(y, x);
  const g = new THREE.Group(); g.name = `Rotor ${n}`; root.add(g);
  const [sx, sy] = anclaje(x, y), z = P.zBrazo, G = P.gondola;
  g.add(caja(`Bisagra brazo ${n}`, 'Brazos', [sx, sy, z], [100, 100, 70], M.negro, 12, 'Articulación de plegado', ang));
  g.add(tubo(`Brazo ${n}`, 'Brazos', [sx, sy, z], [x, y, z], 25, M.carbono, `Tubo de carbono Ø50 · ${Math.round(Math.hypot(x - sx, y - sy))} mm`));
  gondola(g, n, x, y, ang);
  g.add(tubo(`Motor superior ${n}`, 'Motores', [x, y, G.z1], [x, y, 700], P.motor.r, M.motor, 'Motor superior (coaxial)', 40));
  g.add(tubo(`Motor inferior ${n}`, 'Motores', [x, y, 440], [x, y, G.z0], P.motor.r, M.motor, 'Motor inferior (coaxial)', 40));
  g.add(tubo(`Buje superior ${n}`, 'Motores', [x, y, 700], [x, y, 720], 24, M.negro));
  g.add(tubo(`Buje inferior ${n}`, 'Motores', [x, y, 418], [x, y, 440], 24, M.negro));
  if (x < 0) { // difusores centrífugos bajo los brazos traseros, fuera del disco de la hélice inferior
    const d = P.helice / 2 + 50, px = x - Math.cos(ang) * d, py = y - Math.sin(ang) * d;
    g.add(tubo(`Difusor ${n}`, 'Pulverización', [px, py, z], [px, py, 330], 14, M.negro, 'Difusor centrífugo'));
    g.add(tubo(`Disco difusor ${n}`, 'Pulverización', [px, py, 300], [px, py, 330], 42, M.negro, 'Difusor centrífugo'));
    g.add(tubo(`Manguera ${n}`, 'Pulverización', [px + 22, py, z - 20], [px + 22, py, 350], 6, M.manguera));
  }
  for (const [nivel, zp] of [['superior', P.zPalaSup], ['inferior', P.zPalaInf]]) {
    const h = new THREE.Group(); h.name = `Hélice ${nivel} ${n}`; h.position.copy(V(x, y, zp));
    h.userData.giro = (i % 2 ? 1 : -1) * (nivel === 'superior' ? 1 : -1);
    g.add(h);
    if (palas === 'desplegadas') {
      const gp = geomPala(30, P.helice / 2, P.palaE);
      for (const k of [0, 1]) {
        const m = tag(new THREE.Mesh(gp, M.pala), `Pala ${nivel} ${n}`, 'Hélices', 'Hélice plegable 38" (Ø965 mm) · supuesto');
        m.rotation.y = ang + Math.PI / 2 + k * Math.PI + 0.7 * i + (nivel === 'inferior' ? 0.9 : 0);
        h.add(m);
      }
      const dsc = tag(new THREE.Mesh(new THREE.CircleGeometry(P.helice / 2, 96), M.disco), `Barrido hélice ${nivel} ${n}`, 'Barrido', 'Disco barrido Ø965 mm');
      dsc.rotation.x = -Math.PI / 2; dsc.userData.esDisco = true; dsc.castShadow = false;
      h.add(dsc);
    } else {
      const gp = geomPala(-15, P.helice / 2 - 15, P.palaE);
      for (const s of [1, -1]) {
        const m = tag(new THREE.Mesh(gp, M.pala), `Pala plegada ${nivel} ${n}`, 'Hélices', 'Pala plegada sobre el brazo');
        m.rotation.y = ang + Math.PI;
        const dz = nivel === 'superior' ? (s > 0 ? 0 : -13) : (s > 0 ? 0 : 13);
        m.position.copy(V(-Math.sin(ang) * 22 * s, Math.cos(ang) * 22 * s, dz));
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
  g.add(caja(`Bisagra brazo ${n}`, 'Brazos', [(sx + px) / 2, (sy + py) / 2, P.zBrazo], [Math.abs(px - sx) + 60, 90, 70], M.negro, 12, 'Articulación de plegado (transporte)'));
  g.add(tubo(`Brazo ${n}`, 'Brazos', [px, py, P.zBrazo - 40], [px, py, 650], 25, M.carbono, 'Brazo plegado en vertical'));
  g.add(caja(`Góndola ${n}`, 'Brazos', [px, py, 700], [110, 110, 120], M.negro, 14, 'Góndola (posición transporte)'));
  g.add(tubo(`Motores ${n}`, 'Motores', [px, py, 760], [px, py, 857], P.motor.r, M.motor, 'Motores coaxiales en transporte', 40));
  for (const s of [1, -1]) {
    g.add(caja(`Pala plegada ${n}`, 'Hélices', [px + s * 44, py, 540], [12, 60, 460], M.pala, 4, 'Palas plegadas colgando junto al brazo'));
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
