// Rig v3 — CAPA DE ACTUACIÓN (misión A, Fase A). Funciones puras del frame.
// Cada canal tiene su retraso, su cadencia (en uno / en dos) y su curva:
//   ojos lideran (cambian 3 frames antes que la cabeza), la cadera lidera el
//   cuerpo, orejas / panza / cola llegan tarde con muelles sembrados, y todo
//   hold largo lleva micro-movimiento (moving hold). Cero interpolación lineal.
import { EXPRESIONES as EXPR_V1, MIRADAS } from "../tadeo/poses.js";

// Expresiones: las del rig v1 + las nuevas de la Biblia (las registra quien tenga
// el JSON: Tadeo3.jsx en Remotion, medir3.mjs en node).
const EXPRESIONES = { ...EXPR_V1 };
export const registrarExpresiones = (extra) => Object.assign(EXPRESIONES, extra);
import { arco, dos, facil, hash, mezcla, muelle } from "../rig2/mates.js";

// ------------------------------------------------------------ curvas (todas con ease)
// «extremo»: llega rápido y SE PASA, sostiene el extremo (~20 % del tiempo) y
// asienta con inOut. «favorece extremos» = breakdowns pegados a las llaves.
const EXT = 1.07;
export const CURVAS = {
  inOut: (t) => facil("inOut", t),
  out: (t) => facil("out", t),
  outBack: (t) => facil("outBack", t),
  extremo: (t) => (t < 0.55 ? EXT * facil("out", t / 0.55) : t < 0.75 ? EXT : mezcla(EXT, 1, facil("inOut", (t - 0.75) / 0.25))),
};

export const CANALES = {
  ojos: { lag: 0, paso: 1, curva: "out", dur: 3 },
  cejas: { lag: 0, paso: 1, curva: "inOut" },
  cara: { lag: 2, paso: 2 },
  raiz: { lag: 2, paso: 2, curva: "inOut" },
  piernas: { lag: 2, paso: 2, curva: "inOut" },
  cabeza: { lag: 3, paso: 2, curva: "outBack" },
  lomo: { lag: 4, paso: 2, curva: "inOut" },
  pecho: { lag: 4, paso: 2, curva: "inOut" },
  brazos: { lag: 4, paso: 2, curva: "outBack" },
};
export const MUELLES = {
  panza: { lag: 4, k: 0.2, d: 0.45 },
  orejas: { lag: 6, k: 0.22, d: 0.38 },
  cola: { lag: 6, k: 0.16, d: 0.36, porHueso: 2 },
};
export const ANTICIPA = { min: 4, max: 6, amp: 0.14 };
export const HOLD_MIN = 2;          // extremos sostenidos 2-4 frames
export const MOVING_HOLD = 12;      // todo hold más largo lleva micro-movimiento

export const validar = (beats) => {
  for (let i = 0; i < beats.length; i++) {
    const b = beats[i];
    if (b.curva === "linear") throw new Error(`beat ${i}: curva lineal prohibida`);
    const a = b.anticipacion || 0;
    if (a && (a < ANTICIPA.min || a > ANTICIPA.max)) throw new Error(`beat ${i}: anticipación ${a} fuera de 4-6`);
    if (i > 0) {
      const p = beats[i - 1];
      if (b.frameIn < p.frameIn + (p.anticipacion || 0) + p.dur + HOLD_MIN) throw new Error(`beat ${i} (${b.pose.id}) pisa al anterior`);
    }
  }
  return true;
};

const tCanal = (frame, c, b) => {
  const paso = b.paso || c.paso;
  return (paso === 1 ? frame : dos(frame)) - b.frameIn - c.lag;
};
export const progreso = (b, frame, canal) => {
  const c = CANALES[canal];
  const t = tCanal(frame, c, b);
  if (t <= 0) return 0;
  const a = b.anticipacion || 0;
  const amp = a ? ANTICIPA.amp : 0;
  if (t < a) return -amp * facil("inOutSine", t / a);
  const dur = c.dur && canal === "ojos" ? Math.min(c.dur, b.dur) : b.dur;
  // las piernas siguen la curva del beat como la cadera: al aterrizar, pies y cadera llegan juntos
  const curva = CURVAS[(canal === "raiz" || canal === "piernas" || canal === "brazos" || canal === "cabeza") && b.curva ? b.curva : c.curva || "inOut"];
  return mezcla(-amp, 1, curva(Math.min(1, (t - a) / dur)));
};
const resorte = (b, frame, m, extra = 0) => muelle(dos(frame) - b.frameIn - (b.anticipacion || 0) - m.lag - extra, m);

const lerpCeja = (a, b, p) => ({ interior: mezcla(a.interior, b.interior, p), exterior: mezcla(a.exterior, b.exterior, p), arco: mezcla(a.arco, b.arco, p) });
const mirada = (id) => MIRADAS[id] || MIRADAS.camara;

// Mezcla de dos poses v3 con el progreso de cada canal.
export const mezclarPoses = (A, B, P) => {
  const eA = EXPRESIONES[A.expr];
  const eB = EXPRESIONES[B.expr];
  const mA = mirada(A.mirada);
  const mB = mirada(B.mirada);
  const brazo = (l) => {
    const a = A.brazos[l];
    const b = B.brazos[l];
    return {
      obj: arco(a.obj, b.obj, P.brazos, l === "I" ? 0.25 : -0.25),
      codo: b.codo, guante: P.brazos >= 0.5 ? b.guante : a.guante, giro: mezcla(a.giro || 0, b.giro || 0, P.brazos),
    };
  };
  const pierna = (l) => {
    const a = A.piernas[l];
    const b = B.piernas[l];
    const sube = Math.abs(b.obj[0] - a.obj[0]) > 2 ? (b.obj[0] > a.obj[0] ? -0.3 : 0.3) : 0;
    return { obj: arco(a.obj, b.obj, P.piernas, sube), codo: b.codo, pie: P.piernas >= 0.5 ? b.pie : a.pie };
  };
  return {
    id: `${A.id}>${B.id}`,
    raiz: { x: mezcla(A.raiz.x, B.raiz.x, P.raiz), y: mezcla(A.raiz.y, B.raiz.y, P.raiz), rot: mezcla(A.raiz.rot, B.raiz.rot, P.raiz) },
    lomo: mezcla(A.lomo, B.lomo, P.lomo),
    pecho: mezcla(A.pecho, B.pecho, P.pecho),
    squash: mezcla(A.squash, B.squash, P.panza),
    cabeza: { tilt: mezcla(A.cabeza.tilt, B.cabeza.tilt, P.cabeza), dx: mezcla(A.cabeza.dx, B.cabeza.dx, P.cabeza), dy: mezcla(A.cabeza.dy, B.cabeza.dy, P.cabeza), gira: mezcla(A.cabeza.gira, B.cabeza.gira, P.cabeza) },
    mirada: { x: mezcla(mA.x, mB.x, P.ojos), y: mezcla(mA.y, mB.y, P.ojos) },
    cara: {
      ...(P.cara >= 0.5 ? eB : eA),
      cejaI: lerpCeja(eA.cejaI, eB.cejaI, P.cejas), cejaD: lerpCeja(eA.cejaD, eB.cejaD, P.cejas),
      parpadoI: mezcla(eA.parpadoI, eB.parpadoI, P.cejas), parpadoD: mezcla(eA.parpadoD, eB.parpadoD, P.cejas),
      ojo: mezcla(eA.ojo, eB.ojo, P.cejas), pupila: mezcla(eA.pupila, eB.pupila, P.cejas),
      boca: (P.cara >= 0.5 ? B.boca || eB.boca : A.boca || eA.boca), mandibula: P.cara >= 0.5 ? eB.mandibula : eA.mandibula,
    },
    brazos: { I: brazo("I"), D: brazo("D") },
    piernas: { I: pierna("I"), D: pierna("D") },
    cola: { deltas: A.cola.deltas.map((d, i) => mezcla(d, B.cola.deltas[i], P[`cola${i}`])) },
    orejas: { i: mezcla(A.orejas.i, B.orejas.i, P.orejas), d: mezcla(A.orejas.d, B.orejas.d, P.orejas) },
    // swaps correctivos: cambian como un dibujo, a mitad del movimiento de la cadera
    swaps: P.raiz >= 0.5 ? (B.swaps || []) : (A.swaps || []),
  };
};

// Moving hold: respiración, oreja que se mece, cola que colea, cabeza viva.
// Siempre encima (en dos); más visible cuanto más largo el hold.
export const microMovimiento = (p, frame, semilla = 0) => {
  const f = dos(frame);
  const r = Math.sin((2 * Math.PI * f) / 84) + 0.4 * Math.sin((2 * Math.PI * f) / 131 + 1.3);
  const q = JSON.parse(JSON.stringify(p));
  q.squash *= 1 + 0.01 * r;
  q.pecho += 0.8 * r;
  q.cabeza.tilt += 1.2 * Math.sin((2 * Math.PI * f) / 110 + 0.7);
  q.cabeza.dy += 3 * r;
  q.orejas.i += 3 * Math.sin((2 * Math.PI * f) / 72 + hash(1, semilla) * 6);
  q.orejas.d += 3 * Math.sin((2 * Math.PI * f) / 66 + hash(2, semilla) * 6);
  q.cola.deltas = q.cola.deltas.map((d, i) => d + 4 * Math.sin((2 * Math.PI * f) / 60 - i * 0.8));
  return q;
};

// Pose del frame para una línea de beats {pose, frameIn, dur, curva?, anticipacion?, paso?}.
export const resolver = (beats, frame, semilla = 0) => {
  let i = 0;
  for (let k = 0; k < beats.length; k++) if (frame >= beats[k].frameIn) i = k;
  const b = beats[i];
  const A = i > 0 ? beats[i - 1].pose : b.pose;
  const P = {};
  for (const c of Object.keys(CANALES)) P[c] = i === 0 ? 1 : progreso(b, frame, c);
  P.panza = i === 0 ? 1 : resorte(b, frame, MUELLES.panza);
  P.orejas = i === 0 ? 1 : resorte(b, frame, MUELLES.orejas);
  for (let h = 0; h < 4; h++) P[`cola${h}`] = i === 0 ? 1 : resorte(b, frame, MUELLES.cola, h * MUELLES.cola.porHueso);
  return { pose: microMovimiento(mezclarPoses(A, b.pose, P), frame, semilla), progreso: P, beat: i };
};

// Una pose de datos (expr, mirada por nombre) → pose resuelta (cara y mirada numéricas).
const UNOS = new Proxy({}, { get: () => 1 });
export const aplanar = (p) => (p.cara ? p : mezclarPoses(p, p, UNOS));
