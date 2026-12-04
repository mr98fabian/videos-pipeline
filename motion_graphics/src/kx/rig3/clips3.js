// Rig v3 — clips completos con la capa de actuación (Fase B). PUROS: (poses, t) → pose.
//   idle · caminar · correr · saltar · señalar · encogerse · pánico · celebrar
// Cuerpo en dos; correr y pánico en uno (paso 1). Cada acción es una línea de
// beats de la biblioteca (poses3.json) resuelta por actuacion.js: ojos que
// lideran, cadera antes que el pecho, muelles en orejas/panza/cola, moving hold.
import { dos } from "../rig2/mates.js";
import { resolver, validar } from "./actuacion.js";
import { CAMINAR3, CORRER3, caminar3 } from "./logica3.js";

// [pose, dur, curva, anticipacion, hold, paso]
export const ACCIONES3 = {
  idle: [["neutro", 2, null, 0, 40]],
  saltar: [["neutro", 2, null, 0, 6], ["aterrizaje", 6, "inOut", 0, 2], ["saltar_aire", 6, "out", 0, 4], ["aterrizaje", 4, "extremo", 0, 4], ["neutro", 10, "outBack", 0, 8]],
  senalar: [["neutro", 2, null, 0, 6], ["senalar", 8, "extremo", 4, 16]],
  encogerse: [["neutro", 2, null, 0, 6], ["encogerse", 8, "outBack", 4, 18]],
  panico: [["neutro", 2, null, 0, 4], ["panico", 5, "extremo", 4, 6, 1], ["recula", 4, "outBack", 0, 4, 1], ["panico", 4, "extremo", 0, 12, 1]],
  celebrar: [["neutro", 2, null, 0, 6], ["anticipacion", 6, "inOut", 0, 2], ["celebrar", 8, "extremo", 4, 10], ["aterrizaje", 4, "extremo", 0, 4], ["orgulloso", 8, "outBack", 0, 12]],
};
export const linea3 = (P, nombre) => {
  let f = 0;
  const beats = ACCIONES3[nombre].map(([id, dur, curva, anticipacion, hold, paso]) => {
    const b = { pose: P[id], frameIn: f, dur, ...(curva ? { curva } : {}), ...(anticipacion ? { anticipacion } : {}), ...(paso ? { paso } : {}) };
    f += (anticipacion || 0) + dur + hold;
    return b;
  });
  validar(beats);
  return { beats, duracion: f };
};
export const CLIPS3 = ["idle", "caminar", "correr", "saltar", "senalar", "encogerse", "panico", "celebrar"];

// Base de perfil para caminar y correr.
export const perfilBase = (P) => ({ ...P.neutro, id: "perfil", cola: { deltas: [-6, 4, 6, 4] } });
const VEL = { caminar: 7.5, correr: 16 }; // u por frame

// pose del clip en el frame t (desde el inicio del clip). Devuelve también si va de perfil.
export const clip3 = (P, nombre, t, semilla = 0) => {
  if (nombre === "caminar" || nombre === "correr") {
    const corre = nombre === "correr";
    const f = corre ? t : dos(t); // correr va en uno
    const d = VEL[nombre] * f;
    const dB = VEL[nombre] * Math.max(0, f - 4);
    return { pose: caminar3(perfilBase(P), d, dB, corre ? CORRER3 : CAMINAR3).pose, perfil: true, d };
  }
  const { beats } = linea3(P, nombre);
  return { pose: resolver(beats, t, semilla).pose, perfil: false, d: 0 };
};
export const duracionClip = (P, nombre) => (nombre === "caminar" || nombre === "correr" ? 48 : linea3(P, nombre).duracion);
