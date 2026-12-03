// Rig v2 — librería de clips: funciones PURAS del tiempo (o de la distancia) que
// devuelven una Pose. No importan JSON: reciben las poses de la Biblia, así node
// las ejecuta en los tests. Todo en dos y sembrado.
import { EASE, clamp, dos, hash, mezcla } from "./mates.js";
import { resolver, validarBeats } from "./timeline.js";

const copia = (p) => JSON.parse(JSON.stringify(p));

// ------------------------------------------------------------ idle
// Respiración (dos senos inconmensurables), parpadeo sembrado cada 2-4 s y
// micro-miradas. La cabeza nunca queda muerta.
export const PARPADEO = { min: 60, max: 120, perfil: [0.55, 1, 0.45] }; // frames, cierre por paso de dos
export const parpadeos = (duracion, semilla = 0) => {
  const t = [];
  let f = 20 + Math.round(hash(1, semilla) * 30);
  for (let k = 2; f < duracion; k++) {
    t.push(dos(f));
    f += PARPADEO.min + Math.round(hash(k, semilla) * (PARPADEO.max - PARPADEO.min));
  }
  return t;
};
export const parpadeo = (frame, semilla = 0, duracion = 900) => {
  const f = dos(frame);
  for (const t0 of parpadeos(duracion, semilla)) {
    const i = (f - t0) / 2;
    if (i >= 0 && i < PARPADEO.perfil.length) return PARPADEO.perfil[i];
  }
  return 0;
};
export const idle = (base, frame, semilla = 0) => {
  const f = dos(frame);
  const p = copia(base);
  const r = Math.sin((2 * Math.PI * f) / 84) + 0.4 * Math.sin((2 * Math.PI * f) / 131 + 1.3);
  p.torsoSquash = (p.torsoSquash ?? 1) * (1 + 0.009 * r);
  p.head.tilt = (p.head.tilt || 0) + 1.6 * Math.sin((2 * Math.PI * f) / 112 + 0.7) + 0.8 * Math.sin((2 * Math.PI * f) / 47);
  p.head.dy = (p.head.dy || 0) + 3 * r;
  p.tail.rizo += 0.05 * Math.sin((2 * Math.PI * f) / 96);
  // micro-mirada: cada ~3 s, 12 frames mirando a un lado
  const ciclo = Math.floor(f / 90);
  if (hash(ciclo + 50, semilla) > 0.55 && f % 90 >= 40 && f % 90 < 52) p.head.look = hash(ciclo + 70, semilla) > 0.5 ? "izq" : "der";
  return p;
};

// ------------------------------------------------------------ caminar / correr por DISTANCIA
// Un pie en apoyo está quieto en el mundo (cero patinaje por construcción); en
// vuelo viaja en arco al apoyo siguiente. d y S en u; o = 0 o 0,5 (los dos pies).
export const pie = (d, o, S, alto, apoyo = 0.5) => {
  const u = d / S + o;
  const n = Math.floor(u);
  const fr = u - n;
  const X0 = (n - o) * S + S / 4 + (apoyo - 0.5) * S * 0.5;
  if (fr < apoyo) return { x: X0, y: 0, fase: "apoyo", fr: fr / apoyo };
  const s = (fr - apoyo) / (1 - apoyo);
  return { x: X0 + S * EASE.inOut(s), y: alto * Math.sin(Math.PI * s), fase: "vuelo", fr: s };
};
const swapPie = (q) => {
  if (q.fase === "apoyo") return q.fr < 0.15 ? "talon" : q.fr > 0.75 ? "punta" : "plantado";
  return q.fr < 0.3 ? "punta" : q.fr > 0.75 ? "talon" : "colgando";
};
export const ANDAR = {
  caminar: { S: 300, alto: 42, bob: 14, apoyo: 0.5, lean: -3, brazo: 0.75, tobillo: 90, mano: "relajada" },
  correr: { S: 420, alto: 70, bob: 26, apoyo: 0.36, lean: -12, brazo: 0.95, tobillo: 90, mano: "puno" },
};
// d: distancia recorrida (u) en este frame (ya en dos). base: pose de partida (vista de perfil o 3/4).
export const andar = (base, d, modo = "caminar") => {
  const c = ANDAR[modo];
  const p = copia(base);
  const L = pie(d, 0.5, c.S, c.alto, c.apoyo);
  const R = pie(d, 0, c.S, c.alto, c.apoyo);
  const u = d / c.S;
  const bob = c.bob * (1 - Math.cos(4 * Math.PI * u)) / 2;
  p.root.y = (base.root.y || 0) + bob;
  // objetivos de pie absolutos (suelo = 0): el bob sube el cuerpo y el pie sigue en el suelo
  p.legL = { target: [L.x - d, c.tobillo + L.y], footSwap: swapPie(L) };
  p.legR = { target: [R.x - d, c.tobillo + R.y], footSwap: swapPie(R) };
  p.torsoLean = c.lean;
  p.torsoSquash = 1 - 0.03 * Math.cos(4 * Math.PI * u);
  // brazos en oposición: el brazo L va con el pie R
  p.armL = { ...p.armL, target: [base.armL.target[0] + c.brazo * (R.x - d), base.armL.target[1] + 18 * Math.max(0, (R.x - d) / c.S)], handSwap: c.mano };
  p.armR = { ...p.armR, target: [base.armR.target[0] + c.brazo * (L.x - d), base.armR.target[1] + 18 * Math.max(0, (L.x - d) / c.S)], handSwap: c.mano };
  p.head.tilt = (base.head.tilt || 0) + 1.5 * Math.sin(4 * Math.PI * u + 0.6);
  p.tail.alza = base.tail.alza + 6 * Math.sin(4 * Math.PI * u - 1.2);
  p.ears.i = base.ears.i + 5 * Math.sin(4 * Math.PI * u - 0.9);
  p.ears.d = base.ears.d + 5 * Math.sin(4 * Math.PI * u - 0.9);
  return { pose: p, pies: { L, R }, bob };
};
export const caminar = (base, d) => andar(base, d, "caminar").pose;
export const correr = (base, d) => andar(base, d, "correr").pose;

// ------------------------------------------------------------ acciones (pose a pose)
// Cada acción es una línea de beats de la Biblia; el clip devuelve la pose del frame.
const linea = (P, pasos) => {
  let f = 0;
  const beats = pasos.map(([id, dur, easing, anticipation, settle]) => {
    const b = { pose: P[id], frameIn: f, dur, easing, anticipation, settle };
    f += (anticipation || 0) + dur + settle;
    return b;
  });
  validarBeats(beats);
  return beats;
};
export const ACCIONES = {
  jump: [["neutro", 2, "out", 0, 6], ["anticipacion", 6, "inOut", 0, 6], ["celebrar", 8, "outBack", 4, 8], ["desplome", 4, "out", 0, 6], ["neutro", 10, "outBack", 0, 12]],
  point: [["neutro", 2, "out", 0, 6], ["senalar", 8, "outBack", 4, 12]],
  shrug: [["neutro", 2, "out", 0, 6], ["encogerse", 8, "outBack", 4, 12]],
  panic: [["neutro", 2, "out", 0, 6], ["panico", 6, "outBack", 6, 12]],
  celebrate: [["neutro", 2, "out", 0, 6], ["anticipacion", 6, "inOut", 0, 6], ["celebrar", 8, "outBack", 4, 12]],
};
export const accion = (P, nombre, frame) => resolver(linea(P, ACCIONES[nombre]), frame);
export const lineaDe = (P, nombre) => linea(P, ACCIONES[nombre]);

// Clips por nombre: idle, walk, run, jump, point, shrug, panic, celebrate.
// walk/run reciben la distancia en u (ya calculada en dos por quien llama).
export const clip = (P, nombre, t, { semilla = 0, base = null } = {}) => {
  if (nombre === "idle") return idle(base || P.neutro, t, semilla);
  if (nombre === "walk") return caminar(base || P.caminar_contacto, t);
  if (nombre === "run") return correr(base || P.correr_pasada, t);
  return accion(P, nombre, t);
};
export const CLIPS = ["idle", "walk", "run", "jump", "point", "shrug", "panic", "celebrate"];
export { clamp, mezcla };
