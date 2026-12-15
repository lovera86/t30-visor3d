// Modelo paramétrico del hexacóptero agrícola (base Agras T30, versión custom).
// Unidades: milímetros. Sistema de coordenadas "de plano": X = largo (proa +X), Y = ancho, Z = altura.
// three.js usa Y hacia arriba, así que todo pasa por V(x, y, z) -> (x, z, -y).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export const V = (x, y, z) => new THREE.Vector3(x, z, -y);
export const fromThree = (v) => ({ x: v.x, y: -v.z, z: v.y });

// ---------------------------------------------------------------------------
// Parámetros (coinciden con los planos 2D Rev. A)
// ---------------------------------------------------------------------------
export const P = {
  helice: 965.2,               // Ø hélice 38"
  rotores: [                   // posición en planta (x, y) de M1..M6
    [946.5, 504.0], [0, 860.0], [-946.5, 504.0],
    [-946.5, -504.0], [0, -860.0], [946.5, -504.0],
  ],
  zBrazo: 737,                 // eje de brazos
  cuerpo: { L: 840, W: 600, z0: 400, z1: 720 },
  patin: { L: 1000, y: 320, r: 15 },
  motor: { r: 55, z0: 700, z1: 775 },
  palaZ: 783.5, palaE: 12,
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
  carcasa: new THREE.MeshStandardMaterial({ color: 0xe9ecef, roughness: 0.45, metalness: 0.05 }),
  carcasaOsc: new THREE.MeshStandardMaterial({ color: 0x2b2f36, roughness: 0.5, metalness: 0.2 }),
  deposito: new THREE.MeshStandardMaterial({ color: 0xf4f6f8, roughness: 0.3, transparent: true, opacity: 0.85 }),
  acento: new THREE.MeshStandardMaterial({ color: 0x2e9e5b, roughness: 0.4 }),
  carbono: new THREE.MeshStandardMaterial({ color: 0x1b1d21, roughness: 0.35, metalness: 0.3 }),
  motor: new THREE.MeshStandardMaterial({ color: 0x3a3f47, roughness: 0.3, metalness: 0.7 }),
  pala: new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.55, side: THREE.DoubleSide }),
  tren: new THREE.MeshStandardMaterial({ color: 0x8a929c, roughness: 0.35, metalness: 0.6 }),
  boquilla: new THREE.MeshStandardMaterial({ color: 0xd9822b, roughness: 0.5 }),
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
function caja(nombre, grupo, c, s, mat, radio = 0, info = '') {
  const g = radio > 0 ? new RoundedBoxGeometry(s[0], s[2], s[1], 4, radio) : new THREE.BoxGeometry(s[0], s[2], s[1]);
  const m = new THREE.Mesh(g, mat); m.position.copy(V(...c));
  return tag(m, nombre, grupo, info);
}
// cilindro/tubo entre dos puntos de plano a y b
function tubo(nombre, grupo, a, b, r, mat, info = '', seg = 24) {
  const A = V(...a), B = V(...b);
  const len = A.distanceTo(B);
  const g = new THREE.CylinderGeometry(r, r, len, seg);
  const m = new THREE.Mesh(g, mat);
  m.position.copy(A).add(B).multiplyScalar(0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
  return tag(m, nombre, grupo, info);
}
function esfera(nombre, grupo, c, r, mat) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16), mat); m.position.copy(V(...c));
  return tag(m, nombre, grupo);
}

// Pala: forma en planta a lo largo de +u (de u0 a u1), cuerda variable, espesor e.
function geomPala(u0, u1, e) {
  const L = u1 - u0;
  const cuerda = (t) => 34 + 46 * Math.sin(Math.PI * Math.min(1, t * 1.25)) * (1 - 0.45 * t);
  const s = new THREE.Shape();
  const N = 24, top = [], bot = [];
  for (let i = 0; i <= N; i++) {
    const t = i / N, u = u0 + L * t, c = i === N ? 16 : cuerda(t);
    top.push([u, c * 0.42]); bot.push([u, -c * 0.58]);
  }
  s.moveTo(...bot[0]);
  bot.forEach((p) => s.lineTo(...p));
  for (let i = top.length - 1; i >= 0; i--) s.lineTo(...top[i]);
  const g = new THREE.ExtrudeGeometry(s, { depth: e, bevelEnabled: false, curveSegments: 4 });
  // forma en (u, v) de plano -> horizontal en three; extrusión hacia arriba
  g.rotateX(-Math.PI / 2);
  g.translate(0, -e / 2, 0);
  return g;
}

// ---------------------------------------------------------------------------
// Construcción
// ---------------------------------------------------------------------------
function cuerpoYTren(root) {
  const { L, W, z0, z1 } = P.cuerpo;
  const g = new THREE.Group(); g.name = 'Fuselaje'; root.add(g);
  g.add(caja('Fuselaje superior', 'Fuselaje', [0, 0, 670], [L, W, 100], M.carcasa, 40, 'Carcasa superior con electrónica y aviónica'));
  g.add(caja('Depósito de líquido', 'Fuselaje', [0, 0, 515], [700, 520, 230], M.deposito, 60, 'Depósito de pulverización (30 L en el T30 de serie)'));
  g.add(caja('Bandeja inferior', 'Fuselaje', [0, 0, 410], [760, 540, 20], M.carcasaOsc, 8));
  g.add(tubo('Tapa del depósito', 'Fuselaje', [80, 0, 720], [80, 0, 742], 90, M.acento, 'Boca de llenado'));
  g.add(caja('Módulo de batería', 'Fuselaje', [-230, 0, 732], [260, 300, 24], M.carcasaOsc, 10, 'Alojamiento de batería inteligente'));
  g.add(caja('Radar frontal', 'Fuselaje', [432, 0, 590], [40, 220, 120], M.carcasaOsc, 14, 'Radar omnidireccional / FPV frontal'));
  g.add(caja('Radar trasero', 'Fuselaje', [-432, 0, 590], [40, 220, 120], M.carcasaOsc, 14));
  g.add(esfera('Cámara FPV', 'Fuselaje', [445, 0, 680], 26, M.carcasaOsc));
  g.add(caja('Bomba', 'Fuselaje', [0, 0, 385], [220, 160, 30], M.carcasaOsc, 6, 'Bomba de pulverización'));

  const t = new THREE.Group(); t.name = 'Tren de aterrizaje'; root.add(t);
  const { L: pl, y: py, r } = P.patin;
  for (const s of [1, -1]) {
    t.add(tubo(`Patín ${s > 0 ? 'izquierdo' : 'derecho'}`, 'Tren de aterrizaje', [-pl / 2, s * py, r], [pl / 2, s * py, r], r, M.tren, 'Longitud 1000 mm, Ø30'));
    t.add(esfera('Tapón patín', 'Tren de aterrizaje', [pl / 2, s * py, r], r, M.tren));
    t.add(esfera('Tapón patín', 'Tren de aterrizaje', [-pl / 2, s * py, r], r, M.tren));
    for (const sx of [1, -1]) {
      t.add(tubo('Pata', 'Tren de aterrizaje', [sx * 365, s * py, 2 * r], [sx * 285, s * 250, 400], 16, M.tren));
    }
    t.add(tubo('Travesaño tren', 'Tren de aterrizaje', [-300, s * 262, 340], [300, s * 262, 340], 10, M.tren));
  }
}

function rayoCuerpo(x, y) {
  const { L, W } = P.cuerpo;
  const k = Math.min((L / 2) / Math.abs(x || 1e-9), (W / 2) / Math.abs(y || 1e-9));
  return [x * k, y * k];
}

function rotorDesplegado(root, i, x, y, palas) {
  const n = `M${i + 1}`;
  const g = new THREE.Group(); g.name = `Rotor ${n}`; root.add(g);
  const z = P.zBrazo, ang = Math.atan2(y, x);
  const [sx, sy] = rayoCuerpo(x, y);
  g.add(caja(`Bisagra brazo ${n}`, 'Brazos', [sx, sy, z], [90, 90, 56], M.carcasaOsc, 10, 'Articulación de plegado'));
  g.children.at(-1).rotation.y = ang;
  g.add(tubo(`Brazo ${n}`, 'Brazos', [sx, sy, z], [x, y, z], 22, M.carbono, `Tubo de carbono Ø44 · longitud ${Math.round(Math.hypot(x - sx, y - sy))} mm`));
  g.add(tubo(`Motor ${n}`, 'Motores', [x, y, P.motor.z0], [x, y, P.motor.z1], P.motor.r, M.motor, 'Motor Ø110 × 75 mm', 40));
  g.add(tubo(`Buje ${n}`, 'Motores', [x, y, P.motor.z1], [x, y, 790], 24, M.carcasaOsc));
  g.add(tubo(`Boquilla ${n}`, 'Pulverización', [x, y, 640], [x, y, P.motor.z0], 12, M.boquilla, 'Boquilla de pulverización bajo motor'));

  const h = new THREE.Group(); h.name = `Hélice ${n}`; h.position.copy(V(x, y, P.palaZ));
  h.userData.giro = (i % 2 ? 1 : -1);
  g.add(h);
  if (palas === 'desplegadas') {
    const gp = geomPala(30, P.helice / 2, P.palaE);
    for (const k of [0, 1]) {
      const m = tag(new THREE.Mesh(gp, M.pala), `Pala ${n}`, 'Hélices', 'Hélice plegable 38" (Ø965 mm)');
      m.rotation.y = -(ang + Math.PI / 2 + k * Math.PI) - 0.6 * i;
      h.add(m);
    }
    const d = tag(new THREE.Mesh(new THREE.CircleGeometry(P.helice / 2, 96), M.disco), `Barrido hélice ${n}`, 'Barrido', 'Disco barrido Ø965 mm');
    d.rotation.x = -Math.PI / 2; d.userData.esDisco = true; d.castShadow = false;
    h.add(d);
  } else {
    // palas plegadas: paralelas al brazo, apuntando hacia el cuerpo; raíz sobresale 70 mm hacia fuera
    const sal = Math.abs(x) < 1 ? 73 : 58; // ajustado a la envolvente B
    const gp = geomPala(-sal, P.helice / 2 - sal, P.palaE);
    for (const s of [1, -1]) {
      const m = tag(new THREE.Mesh(gp, M.pala), `Pala plegada ${n}`, 'Hélices', 'Pala plegada sobre el brazo');
      m.rotation.y = ang + Math.PI;
      const off = V(-Math.sin(ang) * 20 * s, Math.cos(ang) * 20 * s, s > 0 ? 0 : -13);
      m.position.copy(off);
      h.add(m);
    }
  }
}

function rotorPlegado(root, i, x, y) {
  const n = `M${i + 1}`;
  const g = new THREE.Group(); g.name = `Rotor ${n}`; root.add(g);
  const lateral = Math.abs(x) < 1;
  const px = lateral ? 0 : Math.sign(x) * 530;
  const py = lateral ? Math.sign(y) * 279.3 : Math.sign(y) * 215;
  const [sx, sy] = lateral ? [0, Math.sign(y) * 300] : [Math.sign(x) * 420, Math.sign(y) * 215];
  g.add(caja(`Bisagra brazo ${n}`, 'Brazos', [(sx + px) / 2, (sy + py) / 2, 700], [lateral ? 90 : Math.abs(px - sx) + 50, lateral ? 60 : 90, 70], M.carcasaOsc, 10, 'Articulación de plegado (posición transporte)'));
  g.add(tubo(`Brazo ${n}`, 'Brazos', [px, py, 560], [px, py, 800], 22, M.carbono, 'Brazo plegado en vertical'));
  g.add(tubo(`Motor ${n}`, 'Motores', [px, py, 800], [px, py, 857], P.motor.r, M.motor, 'Motor Ø110', 40));
  // palas colgando a lo largo del brazo
  for (const s of [1, -1]) {
    const c = lateral ? [px + s * 42, py, 570] : [px, py + s * 42, 570];
    const tam = lateral ? [12, 60, 460] : [60, 12, 460];
    g.add(caja(`Pala plegada ${n}`, 'Hélices', c, tam, M.pala, 4, 'Pala plegada en posición de transporte'));
  }
}

export function construirModelo(cfg) {
  const root = new THREE.Group();
  root.name = `T30 custom · Config ${cfg}`;
  cuerpoYTren(root);
  P.rotores.forEach(([x, y], i) => {
    if (cfg === 'C') rotorPlegado(root, i, x, y);
    else rotorDesplegado(root, i, x, y, cfg === 'A' ? 'desplegadas' : 'plegadas');
  });
  return root;
}

// Envolvente real del modelo (en coordenadas de plano)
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
