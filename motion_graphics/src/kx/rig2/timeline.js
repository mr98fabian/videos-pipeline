// Rig v2 — pose a pose. Una línea es una lista de beats
//   { pose, frameIn, dur, easing, anticipation, settle }
// y el estado de cada frame es una mezcla de la pose anterior y la del beat en
// curso, con acción superpuesta (la cabeza manda, el cuerpo sigue) y
// follow-through por muelle SOLO en cola, orejas y panza. Funciones puras.
import { arco, dos, facil, mezcla, muelle } from "./mates.js";

// Retraso de cada capa respecto al beat (frames, múltiplos del paso de dos).
export const RETRASO = { cara: 0, cabeza: 0, raiz: 2, torso: 2, brazos: 2, piernas: 2 };
// Follow-through: retraso 2-4 frames y muelle con rebase.
export const SIGUE = {
  panza: { lag: 2, k: 0.2, d: 0.45 },
  orejas: { lag: 2, k: 0.22, d: 0.4 },
  cola: { lag: 4, k: 0.16, d: 0.38 },
};
export const ANTICIPA = { min: 4, max: 6, amp: 0.16 };
export const HOLD = { min: 6, max: 12 };

export const validarBeats = (beats) => {
  for (let i = 0; i < beats.length; i++) {
    const b = beats[i];
    if (!b.pose) throw new Error(`beat ${i} sin pose`);
    if (b.easing === "linear") throw new Error(`beat ${i}: easing lineal prohibido`);
    const a = b.anticipation || 0;
    if (a && (a < ANTICIPA.min || a > ANTICIPA.max)) throw new Error(`beat ${i}: anticipación ${a} fuera de 4-6`);
    if (i > 0) {
      const p = beats[i - 1];
      const fin = p.frameIn + (p.anticipation || 0) + p.dur + (p.settle ?? HOLD.min);
      if (b.frameIn < fin) throw new Error(`beat ${i} (${b.pose.id}) entra en ${b.frameIn}: el anterior no asienta hasta ${fin}`);
      if ((p.settle ?? HOLD.min) < HOLD.min) throw new Error(`beat ${i - 1}: hold < ${HOLD.min}`);
    }
  }
  return true;
};

// Progreso de una capa: wind-up negativo durante la anticipación, luego el
// easing del beat (outBack por defecto: llega con rebase y asienta).
export const progreso = (b, f, lag = 0) => {
  const t = f - b.frameIn - lag;
  if (t <= 0) return 0;
  const a = b.anticipation || 0;
  const amp = a ? ANTICIPA.amp : 0;
  if (t < a) return -amp * facil("inOutSine", t / a);
  return mezcla(-amp, 1, facil(b.easing || "outBack", (t - a) / b.dur));
};
const sigue = (b, f, s) => muelle(f - b.frameIn - (b.anticipation || 0) - s.lag, s);

const vec = (a, b, p) => [mezcla(a[0], b[0], p), mezcla(a[1], b[1], p)];
const dis = (a, b, p) => (p >= 0.5 ? b : a);

// Mezcla de dos poses con el progreso de cada capa.
export const mezclarPose = (A, B, P) => {
  const brazo = (a, b, lado) => ({
    // la mano viaja en arco (hacia fuera del cuerpo), no en línea recta
    target: arco(a.target, b.target, P.brazos, lado === "L" ? 0.22 : -0.22),
    bend: mezcla(a.bend, b.bend, P.brazos),
    handRot: mezcla(a.handRot || 0, b.handRot || 0, P.brazos),
    handSwap: dis(a.handSwap, b.handSwap, P.brazos),
    layer: dis(a.layer || "delante", b.layer || "delante", P.brazos),
  });
  const pierna = (a, b) => {
    const t = b.target[0] >= a.target[0] ? -0.3 : 0.3; // el pie se levanta: arco hacia arriba
    return { target: arco(a.target, b.target, P.piernas, t), footSwap: dis(a.footSwap, b.footSwap, P.piernas) };
  };
  return {
    id: `${A.id}>${B.id}`,
    root: { x: mezcla(A.root.x, B.root.x, P.raiz), y: mezcla(A.root.y, B.root.y, P.raiz), rot: mezcla(A.root.rot || 0, B.root.rot || 0, P.raiz) },
    torsoSquash: mezcla(A.torsoSquash, B.torsoSquash, P.panza),
    torsoLean: mezcla(A.torsoLean || 0, B.torsoLean || 0, P.torso),
    head: {
      view: dis(A.head.view, B.head.view, P.cabeza),
      look: dis(A.head.look, B.head.look, P.cabeza),
      tilt: mezcla(A.head.tilt || 0, B.head.tilt || 0, P.cabeza),
      dx: mezcla(A.head.dx || 0, B.head.dx || 0, P.cabeza),
      dy: mezcla(A.head.dy || 0, B.head.dy || 0, P.cabeza),
    },
    armL: brazo(A.armL, B.armL, "L"),
    armR: brazo(A.armR, B.armR, "R"),
    legL: pierna(A.legL, B.legL),
    legR: pierna(A.legR, B.legR),
    tail: { rizo: mezcla(A.tail.rizo, B.tail.rizo, P.cola), alza: mezcla(A.tail.alza, B.tail.alza, P.cola) },
    ears: { i: mezcla(A.ears.i, B.ears.i, P.orejas), d: mezcla(A.ears.d, B.ears.d, P.orejas) },
    // la cara cambia la primera (antes que la cabeza termine de moverse)
    expression: P.cara >= 0.3 ? B.expression : A.expression,
    mouth: P.cara >= 0.3 ? B.mouth : A.mouth,
  };
};

// Pose del frame (en dos) para una línea de beats.
export const resolver = (beats, frame) => {
  const f = dos(frame);
  let i = 0;
  for (let k = 0; k < beats.length; k++) if (f >= beats[k].frameIn) i = k;
  const b = beats[i];
  const A = i > 0 ? beats[i - 1].pose : b.pose;
  const P = {};
  for (const c of Object.keys(RETRASO)) P[c] = progreso(b, f, RETRASO[c]);
  for (const c of Object.keys(SIGUE)) P[c] = sigue(b, f, SIGUE[c]);
  if (i === 0) for (const c of Object.keys(P)) P[c] = 1;
  return mezclarPose(A, b.pose, P);
};
