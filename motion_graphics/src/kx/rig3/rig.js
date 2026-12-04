// Rig v3 de Tadeo — NÚCLEO (misión A, Fase A). Funciones puras, sin React.
//   · cuerpo deformable: los contornos trazados del torso son una malla de puntos
//     fija; cada punto lleva pesos de hueso que suman 1 (skinning LBS). La piel
//     de una articulación mezcla los dos huesos y se dobla, no se separa.
//   · extremidades: IK analítica de 2 huesos → curva continua por hombro, codo y
//     muñeca → el mismo tubo trazado de siempre. Un tubo no se corta.
//   · cola: cadena propia de 4 huesos (canal secundario).
// Unidades del rig: u, y hacia arriba, origen entre los pies.
import { COLA_NODOS, MIEMBRO, RIG, espinaDe, evaluar, nodosCurva } from "../tadeo/poses.js";
import { TRAZA } from "../tadeo/traza.js";

// ------------------------------------------------------------ afines [a b c d e f]
export const mul = (A, B) => [
  A[0] * B[0] + A[2] * B[1], A[1] * B[0] + A[3] * B[1], A[0] * B[2] + A[2] * B[3],
  A[1] * B[2] + A[3] * B[3], A[0] * B[4] + A[2] * B[5] + A[4], A[1] * B[4] + A[3] * B[5] + A[5],
];
export const T = (x, y) => [1, 0, 0, 1, x, y];
export const S = (x, y) => [x, 0, 0, y, 0, 0];
export const R = (deg) => {
  const a = (deg * Math.PI) / 180;
  return [Math.cos(a), Math.sin(a), -Math.sin(a), Math.cos(a), 0, 0];
};
export const cadena = (...ms) => ms.reduce((a, b) => mul(a, b));
export const ap = (m, p) => [m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5]];
const alrededor = (p, ...ms) => cadena(T(p[0], p[1]), ...ms, T(-p[0], -p[1]));
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

// ------------------------------------------------------------ vistas: huesos de bind
// pivote = articulación; seg = segmento que «atrae» la piel (pesos por caída).
export const VISTA_FRENTE = {
  id: "frente",
  huesos: {
    raiz: { padre: null, pivote: [0, 222], seg: [[0, 100], [0, 235]] },
    lomo: { padre: "raiz", pivote: [0, 222], seg: [[0, 235], [0, 420]] },
    pecho: { padre: "lomo", pivote: [0, 420], seg: [[0, 420], [0, 600]] },
    cabeza: { padre: "pecho", pivote: [0, 608], seg: [[0, 640], [0, 980]] },
  },
  hombros: { I: [-RIG.hombro[0], RIG.hombro[1]], D: [RIG.hombro[0], RIG.hombro[1]] },
  caderas: { I: [-RIG.cadera[0], RIG.cadera[1]], D: [RIG.cadera[0], RIG.cadera[1]] },
  cola: { base: RIG.cola.base, espejo: false },
};

// Piel del torso frontal: los polígonos trazados de la madre + el cuello.
const elipse = (cx, cy, rx, ry, n = 40) => Array.from({ length: n }, (_, i) => [cx + rx * Math.cos((2 * Math.PI * i) / n), cy + ry * Math.sin((2 * Math.PI * i) / n)]);
export const PIEL_FRENTE = {
  tapon: { tono: "T_FUR", polys: TRAZA.tapon },
  cuello: { tono: "T_FUR", polys: [elipse(RIG.cuelloLocal[0], RIG.cuelloLocal[1] + 10, 140, 75)] },
  torso: { tono: "T_FUR", polys: TRAZA.torso.forma },
  panza: { tono: "T_CREAM", polys: TRAZA.panza.forma },
  sombras: TRAZA.torso.sombras.map((s) => ({ tono: s.tono, polys: s.forma })),
  halo: { tono: "T_FUR_SOMBRA", polys: TRAZA.torso.halo },
  tinta: { tono: "INK", polys: TRAZA.torso.tinta },
};

// ------------------------------------------------------------ pesos (caída automática + ajustes)
const distSeg = (p, [a, b]) => {
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const t = clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy), 0, 1);
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
};
// Cada punto: los 2 huesos más cercanos, peso ∝ 1/(d + 12)^4, normalizado (suma 1).
export const pesosDe = (p, huesos, ajustes = []) => {
  for (const a of ajustes) {
    if (!(p[0] >= a.caja[0] && p[1] >= a.caja[1] && p[0] <= a.caja[2] && p[1] <= a.caja[3])) continue;
    if (!a.rampa) return a.pesos;
    // rampa suave entre dos huesos (sin escalón: la tinta no se rompe)
    const { de, a: hacia, y0, y1, max } = a.rampa;
    const t = clamp((p[1] - y0) / (y1 - y0), 0, 1);
    const w = max * t * t * (3 - 2 * t);
    return w > 0 ? { [de]: 1 - w, [hacia]: w } : { [de]: 1 };
  }
  const ws = Object.entries(huesos).map(([id, h]) => [id, 1 / (distSeg(p, h.seg) + 12) ** 4]).sort((a, b) => b[1] - a[1]).slice(0, 2);
  const s = ws[0][1] + ws[1][1];
  return Object.fromEntries(ws.map(([id, w]) => [id, w / s]));
};
const _cache = new Map();
export const pesarPiel = (vista, piel, ajustes = []) => {
  const k = vista.id;
  if (_cache.has(k)) return _cache.get(k);
  const out = {};
  for (const [nombre, capa] of Object.entries(piel)) {
    const lista = Array.isArray(capa) ? capa : [capa];
    out[nombre] = lista.map((c) => ({ tono: c.tono, polys: c.polys.map((poly) => poly.map((q) => ({ p: q, w: pesosDe(q, vista.huesos, ajustes) }))) }));
  }
  _cache.set(k, out);
  return out;
};
export const deformarPiel = (pesada, Ms) => Object.fromEntries(Object.entries(pesada).map(([n, capas]) => [n, capas.map((c) => ({
  tono: c.tono,
  polys: c.polys.map((poly) => poly.map(({ p, w }) => {
    let x = 0;
    let y = 0;
    for (const id in w) {
      const q = ap(Ms[id], p);
      x += w[id] * q[0];
      y += w[id] * q[1];
    }
    return [x, y];
  })),
}))]));

// ------------------------------------------------------------ FK del tronco
// est: { raiz:{x,y,rot}, lomo, pecho (grados), squash (sy), cabeza:{tilt,dx,dy}, cabezaS:[sx,sy] }
export const matrices = (vista, est) => {
  const H = vista.huesos;
  const sy = est.squash || 1;
  const raiz = cadena(T(est.raiz.x || 0, est.raiz.y || 0), alrededor(H.raiz.pivote, R(-(est.raiz.rot || 0))));
  const lomo = mul(raiz, alrededor(H.lomo.pivote, R(-(est.lomo || 0)), S(1 / sy, sy)));
  const pecho = mul(lomo, alrededor(H.pecho.pivote, R(-(est.pecho || 0))));
  // la cabeza compensa parte del squash del cuerpo (se aplasta solo un 35 %)
  const hy = 1 + 0.35 * (sy - 1);
  const cabeza = mul(pecho, cadena(T(est.cabeza.dx || 0, est.cabeza.dy || 0),
    alrededor(H.cabeza.pivote, R(-(est.cabeza.tilt || 0)), S(sy / hy, hy / sy))));
  return { raiz, lomo, pecho, cabeza };
};

// ------------------------------------------------------------ IK analítica de 2 huesos
// S raíz, Tg objetivo, l1 + l2 largos; signo: lado hacia el que sale el codo.
// Rubber hose: si no llega, estira hasta ×1,3 (y el tubo adelgaza por volumen).
export const ik2 = (Sp, Tg, l1, l2, signo, estiraMax = 1.3) => {
  const dx = Tg[0] - Sp[0];
  const dy = Tg[1] - Sp[1];
  const d = Math.max(1e-6, Math.hypot(dx, dy));
  const k = clamp(d / ((l1 + l2) * 0.985), 1, estiraMax);
  const a = l1 * k;
  const b = l2 * k;
  const dd = Math.min(d, (a + b) * 0.985);
  const A = Math.acos(clamp((a * a + dd * dd - b * b) / (2 * a * dd), -1, 1));
  const base = Math.atan2(dy, dx);
  const E = [Sp[0] + a * Math.cos(base + signo * A), Sp[1] + a * Math.sin(base + signo * A)];
  const W = [Sp[0] + (dx / d) * dd, Sp[1] + (dy / d) * dd];
  return { E, W, estira: k };
};
// Curva continua por raíz, codo y extremo (cuadrática que PASA por el codo).
export const espinaMiembro = (Sp, E, W) => nodosCurva([Sp, [2 * E[0] - (Sp[0] + W[0]) / 2, 2 * E[1] - (Sp[1] + W[1]) / 2], W]);

// ------------------------------------------------------------ cola: cadena de 4 huesos
const COLA_JUNTAS = (() => {
  const e = COLA_NODOS;
  const js = [0, 1, 2, 3, 4].map((i) => evaluar(e, (e.L * i) / 4).c);
  return {
    largos: js.slice(1).map((q, i) => dist(q, js[i])),
    angulos: js.slice(1).map((q, i) => Math.atan2(q[1] - js[i][1], q[0] - js[i][0])),
    base: js[0],
  };
})();
// Catmull-Rom centrípeta por las juntas → polilínea densa → espina.
const catmull = (P, n = 10) => {
  const pts = [];
  const ext = [[2 * P[0][0] - P[1][0], 2 * P[0][1] - P[1][1]], ...P, [2 * P[P.length - 1][0] - P[P.length - 2][0], 2 * P[P.length - 1][1] - P[P.length - 2][1]]];
  for (let i = 1; i < ext.length - 2; i++) {
    const [p0, p1, p2, p3] = [ext[i - 1], ext[i], ext[i + 1], ext[i + 2]];
    for (let j = 0; j < n; j++) {
      const t = j / n;
      const t2 = t * t;
      const t3 = t2 * t;
      pts.push([0, 1].map((c) => 0.5 * (2 * p1[c] + (-p0[c] + p2[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2 + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3)));
    }
  }
  pts.push(P[P.length - 1]);
  return pts;
};
// deltas: 4 ángulos (grados) sumados a los de bind, acumulativos por la cadena.
export const colaCadena = (Mraiz, base, deltas, espejo = false) => {
  const s = espejo ? -1 : 1;
  const b0 = ap(Mraiz, base);
  const giro = Math.atan2(Mraiz[1], Mraiz[0]);
  const js = [b0];
  let acum = 0;
  for (let i = 0; i < 4; i++) {
    acum += (deltas[i] * Math.PI) / 180;
    const a0 = COLA_JUNTAS.angulos[i];
    const ang = espejo ? Math.PI - a0 - acum : a0 + acum;
    const q = js[i];
    js.push([q[0] + COLA_JUNTAS.largos[i] * Math.cos(ang + giro * s), q[1] + COLA_JUNTAS.largos[i] * Math.sin(ang + giro * s)]);
  }
  return { juntas: js, e: espinaDe(catmull(js)) };
};

// ------------------------------------------------------------ largo de los miembros
export const LARGOS = {
  brazo: { I: MIEMBRO.brazo.I.L, D: MIEMBRO.brazo.D.L },
  pierna: { I: MIEMBRO.pierna.I.L, D: MIEMBRO.pierna.D.L },
};

// ------------------------------------------------------------ vista de perfil (vistas.json de kx_vista.py)
// Torso trazado de perfil como piel; cabeza trazada rígida al hueso cabeza.
export const vistaPerfil = (V) => {
  const a = V.anclas;
  const cad = [(a.caderas[0][0] + a.caderas[1][0]) / 2, a.caderas[0][1]];
  return {
    id: "perfil",
    huesos: {
      raiz: { padre: null, pivote: cad, seg: [[cad[0], 100], [cad[0], cad[1] + 15]] },
      lomo: { padre: "raiz", pivote: cad, seg: [[cad[0], cad[1] + 15], [cad[0] + 5, 420]] },
      pecho: { padre: "lomo", pivote: [cad[0] + 5, 420], seg: [[cad[0] + 5, 420], [a.cuello[0], 590]] },
      cabeza: { padre: "pecho", pivote: a.cuello, seg: [[a.cuello[0], 640], [a.cuello[0], 980]] },
    },
    hombros: { I: a.hombros[0], D: a.hombros[1] },
    caderas: { I: a.caderas[0], D: a.caderas[1] },
    cola: { base: a.cola, espejo: true },
    perfil: true,
    ojos: a.ojos,
  };
};
export const pielPerfil = (V) => Object.fromEntries([
  ...V.torso.rellenos.map((r, i) => [`r${i}`, { tono: r.tono, polys: r.caminos }]),
  ["tinta", { tono: "INK", polys: V.torso.tinta }],
]);

// ------------------------------------------------------------ armar: pose v3 → geometría
// signo del codo: hacia fuera en el frente; en perfil, codos atrás y rodillas delante.
const signo = (vista, miembro, l, codo = 1) => {
  if (vista.perfil) return miembro === "brazo" ? -1 : 1;
  return (l === "I" ? -1 : 1) * codo;
};
export const armar = (vista, piel, pose) => {
  const Ms = matrices(vista, { raiz: pose.raiz, lomo: pose.lomo, pecho: pose.pecho, squash: pose.squash, cabeza: pose.cabeza });
  const lado = (l) => (vista.perfil ? "D" : l);
  const brazos = {};
  const piernas = {};
  for (const l of ["I", "D"]) {
    const b = pose.brazos[l];
    const h = ap(Ms.pecho, vista.hombros[l]);
    const L = LARGOS.brazo[lado(l)];
    const k = ik2(h, b.obj, L / 2, L / 2, signo(vista, "brazo", l, b.codo));
    brazos[l] = { ...k, S: h, e: espinaMiembro(h, k.E, k.W), guante: b.guante, giro: b.giro || 0, lado: lado(l) };
    const p = pose.piernas[l];
    const c = ap(Ms.raiz, vista.caderas[l]);
    const Lp = LARGOS.pierna[lado(l)];
    const kp = ik2(c, p.obj, Lp / 2, Lp / 2, signo(vista, "pierna", l, p.codo), 1.25);
    piernas[l] = { ...kp, S: c, e: espinaMiembro(c, kp.E, kp.W), pie: p.pie, lado: lado(l) };
  }
  return {
    Ms,
    piel: deformarPiel(pesarPiel(vista, piel, vista.ajustes || []), Ms),
    brazos, piernas,
    cola: colaCadena(Ms.raiz, vista.cola.base, pose.cola.deltas, vista.cola.espejo),
  };
};
