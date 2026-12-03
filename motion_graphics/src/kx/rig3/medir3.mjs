// Mide el rig v3 sin dibujar (node puro): patinaje, auditoría de curvas,
// moving hold, ojos que lideran y determinismo de la lógica.
//   node src/kx/rig3/medir3.mjs   →  JSON por stdout
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { CANALES, CURVAS, MOVING_HOLD, progreso, registrarExpresiones, resolver } from "./actuacion.js";
import { CAMINAR3, ESC3, beatsProto, caminar3, estadoProto } from "./logica3.js";
import { VISTA_FRENTE, PIEL_FRENTE, armar, vistaPerfil, pielPerfil } from "./rig.js";
import { dos } from "../rig2/mates.js";

const aqui = dirname(fileURLToPath(import.meta.url));
const leer = (p) => JSON.parse(readFileSync(join(aqui, p), "utf-8"));
const BIB = leer("../rig2/biblia.json");
registrarExpresiones(BIB.expresiones_nuevas);
const P = leer("poses3.json").poses;
const AC = leer("../rig2/frase_cues.json").acentos;
const VIS = leer("../rig2/vistas.json");
const VP = vistaPerfil(VIS.perfil);
const PP = pielPerfil(VIS.perfil);
const beats = beatsProto(P, AC);

// 1. Patinaje del caminar: el tobillo (salida de la IK) quieto en el mundo durante el apoyo.
const patinaje = () => {
  const base = { ...P.neutro, cola: { deltas: [0, 0, 0, 0] } };
  let max = 0;
  let tramos = 0;
  for (const l of ["I", "D"]) {
    let ancla = null;
    for (let d = 0; d < 900; d += 2) {
      const { pose, pies } = caminar3(base, d);
      const q = l === "I" ? pies.L : pies.R;
      const W = armar(VP, PP, pose).piernas[l].W;
      const mundo = d + W[0];
      if (q.fase === "apoyo") {
        if (ancla === null) { ancla = mundo; tramos++; }
        max = Math.max(max, Math.abs(mundo - ancla), Math.abs(W[1] - 90));
      } else ancla = null;
    }
  }
  return { tramos, max_u: max };
};

// 2. Auditoría de curvas: en cada beat y canal, la curva se aparta de la recta.
const auditoria = () => {
  const out = {};
  for (const [i, b] of beats.entries()) {
    if (i === 0) continue;
    for (const c of Object.keys(CANALES)) {
      const xs = [];
      for (let f = b.frameIn; f <= b.frameIn + (b.anticipacion || 0) + b.dur + 8; f++) xs.push(progreso(b, f, c));
      const a = xs[0];
      const z = xs[xs.length - 1];
      const dev = Math.max(...xs.map((v, k) => Math.abs(v - (a + ((z - a) * k) / (xs.length - 1)))));
      out[`${b.pose.id}.${c}`] = +dev.toFixed(3);
    }
  }
  const lineales = Object.entries(out).filter(([, v]) => v < 0.02).map(([k]) => k);
  return { canales: Object.keys(out).length, lineales, curvas: Object.keys(CURVAS) };
};

// 3. Moving hold: toda ventana de 12 frames cambia algo.
const movingHold = () => {
  let quietas = 0;
  let ventanas = 0;
  for (let f = 0; f + MOVING_HOLD < ESC3.duracion; f += 4) {
    ventanas++;
    const a = JSON.stringify(estadoProto(P, AC, f).pose);
    const b = JSON.stringify(estadoProto(P, AC, f + MOVING_HOLD).pose);
    if (a === b) quietas++;
  }
  return { ventanas, quietas };
};

// 4. Ojos lideran: primer frame en que se mueven ojos y cabeza en cada beat.
const ojos = () => beats.slice(1).map((b) => {
  let fo = null;
  let fc = null;
  for (let f = b.frameIn; f < b.frameIn + 20; f++) {
    if (fo === null && progreso(b, f, "ojos") !== 0) fo = f;
    if (fc === null && progreso(b, f, "cabeza") !== 0) fc = f;
  }
  return { beat: b.pose.id, ojos: fo, cabeza: fc, ventaja: fc - fo };
});

// 5. Determinismo de la lógica + los acentos del narrador.
const det = () => {
  for (let f = 0; f < ESC3.duracion; f += 5) if (JSON.stringify(estadoProto(P, AC, f)) !== JSON.stringify(estadoProto(P, AC, f))) return false;
  return true;
};
const acentos = AC.map((a) => ESC3.voz + a);
const aterrizajes = beats.slice(-2).map((b) => b.frameIn + (b.anticipacion || 0) + CANALES.raiz.lag + b.dur);

process.stdout.write(JSON.stringify({
  patinaje: patinaje(),
  auditoria_curvas: auditoria(),
  moving_hold: movingHold(),
  ojos_lideran: ojos(),
  determinista: det(),
  acentos_voz: acentos,
  aterrizajes_pose: aterrizajes,
  beats: beats.map((b) => ({ pose: b.pose.id, frameIn: b.frameIn, dur: b.dur, curva: b.curva || null, anticipacion: b.anticipacion || 0 })),
  canales: Object.fromEntries(Object.entries(CANALES).map(([k, v]) => [k, { lag: v.lag, paso: v.paso }])),
  caminar: CAMINAR3,
  en_dos_frente: (() => { let r = 0; for (let f = 0; f < ESC3.duracion - 1; f += 2) { const a = estadoProto(P, AC, f).pose; const b = estadoProto(P, AC, f + 1).pose; const sin = (p) => JSON.stringify({ ...p, mirada: 0, cara: 0 }); if (sin(a) !== sin(b)) r++; } return r; })(),
  _dos: dos(3),
  _armar_ok: !!armar(VISTA_FRENTE, PIEL_FRENTE, estadoProto(P, AC, 140).pose).piel.torso,
}));
