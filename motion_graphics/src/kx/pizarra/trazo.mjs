// Motor de trazo de la pizarra KoreX (Misión 0001, Fase 3).
//
// JS puro, sin imports: lo usan igual el componente de Remotion (KxPizarra.jsx)
// y los tests de CI (`node huella.mjs`), que no tienen node_modules. Nada aquí
// llama a Math.random ni al reloj: todo sale de la semilla, así que el mismo
// guion produce el mismo trazo, bit a bit.
//
// Cómo se dibuja un trazo (Parte A del diseño):
//  1. Esqueleto: cada letra es una polilínea de un solo trazo (alfabeto propio,
//     abajo). Una fuente rellena no se puede "escribir"; un esqueleto sí.
//  2. Mano: jitter perpendicular de baja frecuencia (ruido con semilla) + por
//     letra un giro, escala y caída de renglón pequeños.
//  3. Física: la velocidad objetivo baja con la curvatura (se frena en los
//     vértices) y está limitada por aceleración en las dos direcciones, como el
//     planificador de un brazo: arranca lento, acelera en las rectas, frena antes
//     de cada esquina.
//  4. Ancho: un trazo SVG tiene un solo ancho, así que se dibuja el CONTORNO
//     RELLENO de la línea (estilo perfect-freehand): más grueso donde la mano va
//     lenta (más tinta), más fino donde va rápida, puntas afinadas al apoyar y
//     al levantar el marcador.
//  5. Draw-on: el trazo parcial en el instante t es el contorno hasta la
//     muestra cuyo tiempo acumulado es ≤ t, con cabeza redonda (la punta del
//     marcador). La cola afinada solo aparece cuando la mano llega al final.

// ------------------------------------------------------------------ azar fijo
export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function hashStr(s) {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

// Ruido de valor 1D suave (interpolación coseno) sobre una red con semilla.
function noise1d(seed) {
  const rnd = mulberry32(seed);
  const lattice = Array.from({ length: 64 }, () => rnd() * 2 - 1);
  return (x) => {
    const i = Math.floor(x);
    const f = x - i;
    const a = lattice[((i % 64) + 64) % 64];
    const b = lattice[(((i + 1) % 64) + 64) % 64];
    const u = (1 - Math.cos(f * Math.PI)) / 2;
    return a + (b - a) * u;
  };
}

// ------------------------------------------------------------- parámetros
export const MANO = {
  ds: 3, // px entre muestras del esqueleto
  vmax: 2.4, // px/ms en recta
  vmin: 0.55, // px/ms en el vértice más cerrado
  vEnd: 0.5, // px/ms al apoyar y al levantar
  acc: 0.014, // px/ms² (aceleración y frenado)
  curvK: 0.45, // rad: cuánto giro hace falta para frenar
  jitterPx: 3, // amplitud del temblor perpendicular (crítica F3 #4: 1,5 no se veía)
  jitterLen: 120, // px por periodo: comba lenta, no vibración
  thinning: 0.65, // cuánto adelgaza la velocidad (0 = ancho fijo)
  taperIn: 3, // px de punta al apoyar (fieltro romo, crítica F3 #3)
  taperOut: 5, // px de punta al levantar
  liftMs: 80, // marcador en el aire entre trazos: SIN escalar (Fase 4, crítica F3 #2)
  slant: 0.07, // inclinación de la mano (shear)
  joinPx: 4, // un trazo que empieza a menos de esto del anterior sigue sin levantar
  maxScale: 3, // por encima, la mano corre más que una persona: aviso de guion (crítica F3 #1)
};

// ------------------------------------------------------ alfabeto de un trazo
// Rejilla de letra: x 0..w, y 0 (alto de mayúscula) .. 10 (renglón), y hacia abajo.
const arc = (cx, cy, rx, ry, a0, a1, n = 16) => {
  const p = [];
  for (let i = 0; i <= n; i++) {
    const a = ((a0 + ((a1 - a0) * i) / n) * Math.PI) / 180;
    p.push([cx + rx * Math.cos(a), cy + ry * Math.sin(a)]);
  }
  return p;
};
const cat = (...parts) => parts.flat();

const S_STROKE = cat(arc(3, 2.6, 2.8, 2.6, -15, -270), arc(3, 7.4, 3, 2.6, -90, 165));
const P_STROKES = [[[0, 10], [0, 0]], cat([[0, 0], [3, 0]], arc(3, 2.7, 2.8, 2.7, -90, 90, 12), [[0, 5.4]])];
const O_STROKE = arc(3.5, 5, 3.5, 5, -100, 265, 24);

export const GLYPHS = {
  A: { w: 7, s: [[[0, 10], [3.5, 0], [7, 10]], [[1.4, 6.2], [5.6, 6.2]]] },
  B: {
    w: 6,
    s: [
      [[0, 10], [0, 0]],
      cat([[0, 0], [3, 0]], arc(3, 2.4, 2.6, 2.4, -90, 90, 12), [[0, 4.8]]),
      cat([[0, 4.8]], arc(3.2, 7.4, 2.8, 2.6, -90, 90, 12), [[0, 10]]),
    ],
  },
  C: { w: 6.5, s: [arc(3.4, 5, 3.2, 5, -40, -320, 22)] },
  D: { w: 6.5, s: [[[0, 0], [0, 10]], cat([[0, 0], [2.2, 0]], arc(2.2, 5, 4.2, 5, -90, 90, 18), [[0, 10]])] },
  G: { w: 6.5, s: [cat(arc(3.4, 5, 3.2, 5, -30, -320, 22), [[6.4, 5.6], [3.8, 5.6]])] },
  I: { w: 1, s: [[[0.5, 0], [0.5, 10]]] },
  N: { w: 6.5, s: [[[0, 10], [0, 0], [6.5, 10], [6.5, 0]]] },
  T: { w: 6, s: [[[0, 0], [6, 0]], [[3, 0], [3, 10]]] },
  E: { w: 5.5, s: [[[5.5, 0], [0, 0], [0, 10], [5.5, 10]], [[0, 5], [4.2, 5]]] },
  L: { w: 5, s: [[[0, 0], [0, 10], [5, 10]]] },
  M: { w: 7.5, s: [[[0, 10], [0.3, 0], [3.75, 6.5], [7.2, 0], [7.5, 10]]] },
  O: { w: 7, s: [O_STROKE] },
  P: { w: 6, s: P_STROKES },
  Q: { w: 7, s: [O_STROKE, [[4.3, 7.2], [7.3, 10.6]]] },
  R: { w: 6, s: [...P_STROKES, [[2.4, 5.4], [6, 10]]] },
  S: { w: 6, s: [S_STROKE] },
  U: { w: 7, s: [cat([[0, 0], [0, 6.5]], arc(3.5, 6.5, 3.5, 3.5, 180, 0, 16), [[7, 0]])] },
  0: { w: 6, s: [arc(3, 5, 3, 5, -100, 265, 24)] },
  1: { w: 4, s: [[[0.5, 2.2], [3, 0], [3, 10]]] },
  2: { w: 6, s: [cat(arc(3, 3, 3, 3, -165, 30, 14), [[0, 10], [6.2, 10]])] },
  3: { w: 6, s: [cat(arc(3, 2.5, 2.8, 2.5, -160, 90, 14), arc(3, 7.5, 3.1, 2.5, -90, 160, 14))] },
  4: { w: 6.5, s: [[[4.8, 10], [4.8, 0], [0, 7], [6.5, 7]]] },
  5: { w: 6, s: [cat([[5.8, 0], [1, 0], [0.5, 4.6]], arc(3, 7, 3, 3, -140, 150, 16))] },
  6: { w: 6, s: [cat(arc(3.2, 5, 3.2, 5, -55, -270, 16), arc(3.2, 7.1, 3, 2.9, 90, -200, 16))] },
  7: { w: 6, s: [[[0, 0], [6, 0], [2.2, 10]]] },
  8: { w: 6, s: [arc(3, 2.5, 2.5, 2.5, 90, 450, 18), arc(3, 7.5, 3, 2.5, -90, 270, 18)] },
  9: { w: 6, s: [cat(arc(3, 3, 3, 3, 0, -360, 20), [[6, 3], [5, 10]])] },
  $: { w: 6, s: [S_STROKE, [[3, -1.4], [3, 11.4]]] },
  "+": { w: 6, s: [[[0, 5], [6, 5]], [[3, 2], [3, 8]]] },
  "-": { w: 5, s: [[[0, 5.2], [5, 5.2]]] },
  "=": { w: 6, s: [[[0, 3.6], [6, 3.6]], [[0, 6.6], [6, 6.6]]] },
  "×": { w: 5.5, s: [[[0.3, 2.6], [5.3, 7.6]], [[5.3, 2.6], [0.3, 7.6]]] },
  " ": { w: 2.5, s: [] },
};
const TRACKING = 2.0; // unidades de rejilla entre letras

// ------------------------------------------------------------- composición
// Texto → trazos en px. La mano no repite la letra: cada una recibe su giro,
// escala y caída de renglón de la semilla del elemento.
export function layoutText(text, { x, y, cap, seed }) {
  const rnd = mulberry32(seed);
  const u = cap / 10;
  const strokes = [];
  let pen = x;
  for (const ch of String(text).toUpperCase()) {
    const g = GLYPHS[ch];
    if (!g) throw new Error(`pizarra: sin esqueleto para «${ch}»`);
    const rot = ((rnd() * 2 - 1) * 2.5 * Math.PI) / 180;
    const sc = 1 + (rnd() * 2 - 1) * 0.05;
    const dy = (rnd() * 2 - 1) * cap * 0.03;
    const cx = (g.w / 2) * u;
    const cy = 5 * u;
    const cos = Math.cos(rot);
    const sin = Math.sin(rot);
    for (const s of g.s) {
      strokes.push(
        s.map(([gx, gy]) => {
          let px = (gx * u - cx) * sc;
          let py = (gy * u - cy) * sc;
          px += (cy - (py + cy)) * MANO.slant; // la mano inclina hacia la derecha
          const rx = px * cos - py * sin;
          const ry = px * sin + py * cos;
          return [pen + cx + rx, y + cy + ry + dy];
        }),
      );
    }
    pen += (g.w + TRACKING) * u * sc;
  }
  return strokes;
}

function bboxOf(strokes) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const s of strokes) for (const [x, y] of s) {
    x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
  }
  return { x0, y0, x1, y1 };
}

// Gesto de tachado: una X de dos trazos con barriga, más ancha que la palabra.
function crossStrokes(b, rnd) {
  const pad = 14;
  const bow = (a, c) => {
    const mx = (a[0] + c[0]) / 2, my = (a[1] + c[1]) / 2;
    const len = Math.hypot(c[0] - a[0], c[1] - a[1]);
    const nx = -(c[1] - a[1]) / len, ny = (c[0] - a[0]) / len;
    const k = (rnd() * 2 - 1) * 0.04 * len;
    return [a, [mx + nx * k, my + ny * k], c];
  };
  return [
    bow([b.x0 - pad, b.y0 - pad], [b.x1 + pad, b.y1 + pad]),
    bow([b.x1 + pad, b.y0 - pad * 0.6], [b.x0 - pad * 0.6, b.y1 + pad]),
  ];
}

// Subrayado: una línea algo ondulada bajo la palabra.
function underlineStrokes(b, rnd) {
  const y = b.y1 + 16;
  const pts = [];
  for (let i = 0; i <= 6; i++) {
    const x = b.x0 - 10 + ((b.x1 - b.x0 + 26) * i) / 6;
    pts.push([x, y + Math.sin(i * 1.1 + rnd() * 0.6) * 3 - i * 0.6]);
  }
  return [pts];
}

// --------------------------------------------------------------- un trazo
function resample(poly, ds) {
  const out = [poly[0]];
  let carry = 0;
  for (let i = 1; i < poly.length; i++) {
    const [ax, ay] = poly[i - 1];
    const [bx, by] = poly[i];
    const seg = Math.hypot(bx - ax, by - ay);
    let d = ds - carry;
    while (d <= seg) {
      const t = d / seg;
      out.push([ax + (bx - ax) * t, ay + (by - ay) * t]);
      d += ds;
    }
    carry = seg - (d - ds);
  }
  const last = poly[poly.length - 1];
  const tail = out[out.length - 1];
  if (Math.hypot(last[0] - tail[0], last[1] - tail[1]) > ds * 0.25) out.push(last);
  return out;
}

const turnAt = (p, i) => {
  const a = p[Math.max(0, i - 2)], b = p[i], c = p[Math.min(p.length - 1, i + 2)];
  const v1 = [b[0] - a[0], b[1] - a[1]], v2 = [c[0] - b[0], c[1] - b[1]];
  const l1 = Math.hypot(...v1), l2 = Math.hypot(...v2);
  if (l1 < 1e-6 || l2 < 1e-6) return 0;
  const cos = Math.max(-1, Math.min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)));
  return Math.acos(cos);
};

export function buildStroke(poly, { width, seed }) {
  const m = MANO;
  let p = resample(poly, m.ds);
  if (p.length < 2) p = [poly[0], [poly[0][0] + 0.5, poly[0][1]]];
  const n = p.length;

  // longitud acumulada
  const s = new Array(n).fill(0);
  for (let i = 1; i < n; i++) s[i] = s[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
  const L = s[n - 1] || 1;

  // normales (antes del temblor, para que el temblor sea perpendicular)
  const nrm = p.map((_, i) => {
    const a = p[Math.max(0, i - 1)], b = p[Math.min(n - 1, i + 1)];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const l = Math.hypot(dx, dy) || 1;
    return [-dy / l, dx / l];
  });

  // temblor de mano
  const nz = noise1d(seed);
  const nzW = noise1d(seed ^ 0x9e3779b9);
  const phase = mulberry32(seed)() * 50;
  p = p.map(([x, y], i) => {
    const k = nz(s[i] / m.jitterLen + phase) * m.jitterPx;
    return [x + nrm[i][0] * k, y + nrm[i][1] * k];
  });

  // velocidad: frena en vértices, acelera en rectas, límite de aceleración
  const v = p.map((_, i) => {
    const turn = turnAt(p, i);
    return m.vmin + (m.vmax - m.vmin) * Math.exp(-turn / m.curvK);
  });
  v[0] = Math.min(v[0], m.vEnd);
  v[n - 1] = Math.min(v[n - 1], m.vEnd);
  for (let i = 1; i < n; i++) v[i] = Math.min(v[i], Math.sqrt(v[i - 1] ** 2 + 2 * m.acc * (s[i] - s[i - 1])));
  for (let i = n - 2; i >= 0; i--) v[i] = Math.min(v[i], Math.sqrt(v[i + 1] ** 2 + 2 * m.acc * (s[i + 1] - s[i])));

  // tiempo acumulado (ms)
  const t = new Array(n).fill(0);
  for (let i = 1; i < n; i++) t[i] = t[i - 1] + (s[i] - s[i - 1]) / ((v[i] + v[i - 1]) / 2);

  // ancho: lento = más tinta; puntas afinadas
  const w = p.map((_, i) => {
    const speed = v[i] / m.vmax;
    let wi = width * (1 + m.thinning * (0.5 - speed)) * (1 + nzW(s[i] / 40) * 0.06);
    const tin = Math.min(1, s[i] / m.taperIn);
    const tout = Math.min(1, (L - s[i]) / m.taperOut);
    wi *= Math.max(0.7, Math.sqrt(tin)) * Math.max(0.7, Math.sqrt(tout));
    return wi;
  });
  // suavizado del ancho (la tinta no salta de una muestra a otra)
  const ws = w.map((_, i) => {
    let a = 0, c = 0;
    for (let j = Math.max(0, i - 2); j <= Math.min(n - 1, i + 2); j++) { a += w[j]; c++; }
    return a / c;
  });

  // normales finales sobre el trazo con temblor
  const nf = p.map((_, i) => {
    const a = p[Math.max(0, i - 1)], b = p[Math.min(n - 1, i + 1)];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const l = Math.hypot(dx, dy) || 1;
    return [-dy / l, dx / l];
  });

  return { p, w: ws, t, nrm: nf, duration: t[n - 1], length: L };
}

const f1 = (x) => (Math.round(x * 10) / 10).toFixed(1);

function cap(cx, cy, r, ang0, out, steps = 6) {
  for (let k = 1; k < steps; k++) {
    const a = ang0 + (Math.PI * k) / steps;
    out.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]);
  }
}

// Contorno relleno del trazo dibujado hasta `tLocal` ms. null = aún no empieza.
export function strokeOutline(st, tLocal) {
  if (tLocal <= 0) return null;
  const { p, w, t, nrm } = st;
  const n = p.length;
  let k = 0;
  while (k + 1 < n && t[k + 1] <= tLocal) k++;
  const pts = p.slice(0, k + 1);
  const ws = w.slice(0, k + 1);
  const ns = nrm.slice(0, k + 1);
  if (k + 1 < n) {
    const f = Math.min(1, (tLocal - t[k]) / Math.max(1e-6, t[k + 1] - t[k]));
    pts.push([p[k][0] + (p[k + 1][0] - p[k][0]) * f, p[k][1] + (p[k + 1][1] - p[k][1]) * f]);
    ws.push(w[k] + (w[k + 1] - w[k]) * f);
    ns.push(nrm[k + 1]);
  }
  if (pts.length < 2) {
    const r = Math.max(0.6, ws[0] / 2);
    const out = [];
    cap(pts[0][0], pts[0][1], r, 0, out, 12);
    cap(pts[0][0], pts[0][1], r, Math.PI, out, 12);
    return "M" + out.map(([x, y]) => `${f1(x)} ${f1(y)}`).join(" L") + " Z";
  }
  const left = [], right = [];
  for (let i = 0; i < pts.length; i++) {
    const r = ws[i] / 2;
    left.push([pts[i][0] + ns[i][0] * r, pts[i][1] + ns[i][1] * r]);
    right.push([pts[i][0] - ns[i][0] * r, pts[i][1] - ns[i][1] * r]);
  }
  const out = [...left];
  // cabeza: semicírculo de la punta del marcador
  const hn = ns[ns.length - 1];
  const he = pts[pts.length - 1];
  cap(he[0], he[1], ws[ws.length - 1] / 2, Math.atan2(hn[1], hn[0]), out);
  out.push(...right.reverse());
  // cola: semicírculo del apoyo
  const tn = ns[0];
  cap(pts[0][0], pts[0][1], ws[0] / 2, Math.atan2(-tn[1], -tn[0]), out);
  return "M" + out.map(([x, y]) => `${f1(x)} ${f1(y)}`).join(" L") + " Z";
}

// La X y la raya empiezan por el extremo más cercano a donde se quedó el marcador
// (revisión cuadro por cuadro, 29 nov): si no, tras SOBREGIRO la X arrancaba en la
// esquina opuesta y el marcador cruzaba ~320 px en un cuadro. Un trazo se puede
// recorrer en los dos sentidos: se elige trazo y sentido, el resto queda en su orden.
function nearestFirst(skel, p) {
  let best = null;
  skel.forEach((poly, j) => {
    for (const rev of [false, true]) {
      const q = rev ? poly[poly.length - 1] : poly[0];
      const d = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (!best || d < best.d) best = { d, j, rev };
    }
  });
  if (!best) return skel;
  const first = best.rev ? [...skel[best.j]].reverse() : skel[best.j];
  return [first, ...skel.filter((_, j) => j !== best.j)];
}

// ------------------------------------------------------------------ pizarra
// elements: [{id, kind: "text"|"x"|"line", text?, ref?, x?, y?, cap?, width?,
//             ink: "ink"|"debt", idea, startMs}]
// Devuelve la pizarra lista: trazos con geometría y horario por elemento.
export function prepareBoard(elements, seed) {
  const byId = {};
  const sorted = [...elements].sort((a, b) => a.startMs - b.startMs);
  const out = [];
  for (const el0 of elements) {
    let el = el0;
    const es = (seed ^ hashStr(el.id)) >>> 0;
    const rnd = mulberry32(es ^ 0x51ed270b);
    let skel;
    if (el.kind === "text") skel = layoutText(el.text, { x: el.x, y: el.y, cap: el.cap, seed: es });
    else if (el.kind === "x") skel = crossStrokes(byId[el.ref].bbox, rnd);
    else if (el.kind === "line") skel = underlineStrokes(byId[el.ref].bbox, rnd);
    else throw new Error(`pizarra: tipo desconocido ${el.kind}`);
    if (el.kind !== "text") {
      const prev = out.filter((o) => o.startMs < el.startMs).sort((a, b) => b.startMs - a.startMs)[0];
      if (prev) {
        const st = prev.strokes[prev.strokes.length - 1];
        skel = nearestFirst(skel, st.p[st.p.length - 1]);
      }
    }
    const width = el.width || (el.kind === "text" ? Math.max(6, el.cap * 0.115) : 13);
    const strokes = skel.map((poly, j) => buildStroke(poly, { width, seed: (es + j * 7919) >>> 0 }));
    // El marcador tiene que poder llegar: si el hueco desde el elemento anterior no
    // alcanza para viajar a la velocidad máxima de la mano (MARKER.maxPxFrame, con el
    // coseno de markerAt), primero se acelera el anterior para que acabe antes (si su
    // mano no pasa de MANO.maxScale); si no cabe, este arranca un poco tarde, como
    // mucho MARKER.lateMaxMs (dentro de la tolerancia de sincronía de kx_pizarra, 120 ms).
    const prevT = out.filter((o) => o.startMs < el.startMs).sort((a, b) => b.startMs - a.startMs)[0];
    if (prevT) {
      const st = prevT.strokes[prevT.strokes.length - 1];
      const pe = st.p[st.p.length - 1], ps = strokes[0].p[0];
      const need = (Math.PI / 2) * Math.hypot(ps[0] - pe[0], ps[1] - pe[1]) / (MARKER.maxPxFrame * 0.03);
      const falta = need - (el.startMs - prevT.endMs);
      if (falta > 0) {
        const ink = prevT.strokes.reduce((a, s) => a + s.duration, 0);
        const air = prevT.sched.reduce((a, s) => a + s.lift, 0);
        const room = prevT.endMs - prevT.startMs - falta - air;
        const sc = room > 0 ? Math.max(prevT.scale, ink / room) : Infinity;
        if (sc <= MANO.maxScale) {
          let cur = 0;
          prevT.sched = prevT.strokes.map((s, j) => {
            cur += prevT.sched[j].lift;
            const t0 = cur;
            cur += s.duration / sc;
            return { t0, t1: cur, lift: prevT.sched[j].lift };
          });
          prevT.scale = sc;
          prevT.endMs = prevT.startMs + cur;
        } else {
          el = { ...el, startMs: Math.round(el.startMs + Math.min(MARKER.lateMaxMs, falta)) };
        }
      }
    }

    // horario: los trazos en orden, con el marcador en el aire entre trazos.
    // Si la escritura natural no cabe antes del siguiente elemento, la mano se
    // acelera (escala de tiempo) en vez de pisar la siguiente palabra.
    // El aire entre trazos (liftMs) NO se escala: la mano acelera el trazo, no
    // el viaje del marcador (Fase 4). El presupuesto lo descuenta antes.
    // Un trazo que arranca donde acabó el anterior (la B, la D) no levanta el
    // marcador: la mano sigue. Los demás huecos son aire de liftMs.
    const lifts = strokes.map((st, j) => {
      if (j === 0) return 0;
      const pe = strokes[j - 1].p[strokes[j - 1].p.length - 1], ps = st.p[0];
      return Math.hypot(ps[0] - pe[0], ps[1] - pe[1]) <= MANO.joinPx ? 0 : MANO.liftMs;
    });
    const ink = strokes.reduce((a, st) => a + st.duration, 0);
    const air = lifts.reduce((a, v) => a + v, 0);
    const natural = ink + air;
    const next = sorted.find((o) => o.startMs > el.startMs);
    // el último elemento acaba antes de `untilMs` (fin de su escena) si lo trae:
    // sin eso se dibujaba más allá del corte y la palabra quedaba a medias.
    const budget = next ? next.startMs - el.startMs - 80 : el.untilMs != null ? el.untilMs - el.startMs - 80 : Infinity;
    const scale = Math.max(1, ink / Math.max(1, budget - air));
    let cur = 0;
    const sched = strokes.map((st, j) => {
      cur += lifts[j];
      const t0 = cur;
      cur += st.duration / scale;
      return { t0, t1: cur, lift: lifts[j] };
    });
    const item = { ...el, strokes, cueMs: el0.startMs, sched, scale, natural, budget, endMs: el.startMs + cur, bbox: bboxOf(skel) };
    byId[el.id] = item;
    out.push(item);
  }
  return out;
}

// Estado de la pizarra en el instante ms: qué se ve, de qué tinta y con cuánta
// atenuación. Mapa continuo: lo escrito no se borra; las ideas ya explicadas
// bajan de tono cuando arranca una idea nueva.
export const FADE_MS = 350;
export function boardAt(board, ms) {
  const started = board.filter((el) => ms > el.startMs);
  const active = started.reduce((a, el) => Math.max(a, el.idea), -1);
  const activeStart = Math.min(...board.filter((el) => el.idea === active).map((el) => el.startMs));
  const items = [];
  for (const el of started) {
    const local = ms - el.startMs;
    const paths = [];
    el.strokes.forEach((st, j) => {
      const { t0, t1 } = el.sched[j];
      if (local <= t0) return;
      const tl = Math.min(st.duration, (local - t0) * el.scale);
      const d = strokeOutline(st, local >= t1 ? st.duration : tl);
      if (d) paths.push(d);
    });
    const fade = el.idea < active ? Math.min(1, Math.max(0, (ms - activeStart) / FADE_MS)) : 0;
    items.push({ id: el.id, ink: el.ink, fade, paths });
  }
  return items;
}

// Estadística de ancho por elemento (para la evidencia: el ancho varía de verdad).
export function widthStats(board) {
  return board.map((el) => {
    const all = el.strokes.flatMap((st) => st.w.slice(Math.ceil(st.w.length * 0.2), Math.floor(st.w.length * 0.8)));
    const mn = Math.min(...all), mx = Math.max(...all);
    return { id: el.id, wMin: Math.round(mn * 100) / 100, wMax: Math.round(mx * 100) / 100, ratio: Math.round((mn / mx) * 1000) / 1000 };
  });
}

// ------------------------------------------------------- sprite del marcador
// Dónde está la punta del rotulador en el instante ms (Fase 4, crítica F3 #2).
//  down: true  → apoyado, en la cabeza del trazo que se dibuja.
//  down: false → en el aire: entre trazos (liftMs, sin escalar), esperando
//                tras un elemento o viajando al siguiente (≤ MARKER.travelMs
//                antes de su palabra). null = retirado (hueco > MARKER.retireMs).
//  a: opacidad 0..1. Corrección C3 (29 nov): el marcador ya no se teletransporta.
//     Al retirarse se funde en su sitio (fadeMs); al volver ENTRA VIAJANDO desde
//     su lado de reposo (entry, arriba a la derecha de la punta) mientras se funde
//     de 0 a 1, así que nunca aparece opaco en un sitio nuevo.
//  maxPxFrame: lo más que puede moverse entre dos cuadros (30 fps): la mano más rápida
//     que el motor admite, la recta a MANO.vmax con la aceleración máxima MANO.maxScale
//     (2,4 px/ms × 3 × 33,3 ms = 240 px). Lo usa el chequeo de continuidad del gate.
// Función pura del tiempo: determinista como el resto del motor.
export const MARKER = { travelMs: 300, retireMs: 1500, lift: 1, fadeMs: 400, entry: [150, -110], lateMaxMs: 100,
  maxPxFrame: Math.round((MANO.vmax * MANO.maxScale * 1000) / 30) };

function headAt(st, tl) {
  const { p, t } = st;
  if (tl <= 0) return p[0];
  if (tl >= st.duration) return p[p.length - 1];
  let k = 0;
  while (k + 1 < p.length && t[k + 1] <= tl) k++;
  const f = Math.min(1, (tl - t[k]) / Math.max(1e-6, t[k + 1] - t[k]));
  return [p[k][0] + (p[k + 1][0] - p[k][0]) * f, p[k][1] + (p[k + 1][1] - p[k][1]) * f];
}
const ease = (u) => (1 - Math.cos(Math.PI * Math.min(1, Math.max(0, u)))) / 2;
const lerp2 = (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
const r1 = (v) => Math.round(v * 10) / 10;
const r2 = (v) => Math.round(v * 100) / 100;
const at = (pt, down, a = 1) => ({ x: r1(pt[0]), y: r1(pt[1]), down, a: r2(a) });
// entrada: viaja desde el lado de reposo hasta la punta del trazo, fundiéndose
function entering(target, msLeft) {
  const u = ease(1 - msLeft / MARKER.travelMs);
  const from = [target[0] + MARKER.entry[0], target[1] + MARKER.entry[1]];
  return at(lerp2(from, target, u), false, u);
}

export function markerAt(board, ms) {
  const els = [...board].sort((a, b) => a.startMs - b.startMs);
  if (!els.length || ms < els[0].startMs - MARKER.travelMs) return null;
  const startOf = (el) => el.strokes[0].p[0];
  const endOf = (el) => { const st = el.strokes[el.strokes.length - 1]; return st.p[st.p.length - 1]; };
  for (let i = 0; i < els.length; i++) {
    const el = els[i];
    const local = ms - el.startMs;
    if (local >= 0 && ms <= el.endMs) {
      for (let j = 0; j < el.strokes.length; j++) {
        const { t0, t1 } = el.sched[j];
        if (local >= t0 && local <= t1) {
          return at(headAt(el.strokes[j], (local - t0) * el.scale), true);
        }
        const nx = el.sched[j + 1];
        if (nx && local > t1 && local < nx.t0) {
          const st = el.strokes[j];
          const a = st.p[st.p.length - 1], b = el.strokes[j + 1].p[0];
          return at(lerp2(a, b, ease((local - t1) / (nx.t0 - t1))), false);
        }
      }
    }
    const nxt = els[i + 1];
    if (ms > el.endMs && (!nxt || ms < nxt.startMs)) {
      const gap = nxt ? nxt.startMs - el.endMs : Infinity;
      if (gap > MARKER.retireMs) {
        const out = ms - el.endMs;
        if (out < MARKER.fadeMs) return at(endOf(el), false, 1 - ease(out / MARKER.fadeMs));
        if (nxt && nxt.startMs - ms <= MARKER.travelMs) return entering(startOf(nxt), nxt.startMs - ms);
        return null;
      }
      const tr = Math.min(MARKER.travelMs, gap);
      const u = nxt ? ease(1 - (nxt.startMs - ms) / tr) : 0;
      return at(nxt ? lerp2(endOf(el), startOf(nxt), u) : endOf(el), false);
    }
    if (i === 0 && ms < el.startMs) return entering(startOf(el), el.startMs - ms);
  }
  return null;
}
