// Rig v3 — CINE (Fase C): cámara 2.5D, micro-sacudida e eventos de sonido.
// PURO: (frame) → cámara; (poses, acentos) → eventos. Sin React ni JSON.
import { EASE, hash } from "../rig2/mates.js";
import { CANALES } from "./actuacion.js";
import { ESCB, beatsB, distanciaB } from "./logica3.js";

export const CINE = {
  duracion: ESCB.duracion,
  push: [1, 1.08],               // push-in lento de toda la escena
  centro: [540, 1700],        // el push empuja hacia el suelo: los pies no salen de cuadro
  // profundidad de cada capa: cuánto la mueven el pan y el push (parallax)
  capas: { fondo: 0.35, medio: 0.7, tadeo: 1, frente: 1.45 },
  panSigue: 0.3,                 // la cámara acompaña el paso, sin pegarse
  impactos: [{ f: ESCB.numeroIn, a: 5, tipo: "pop" }],
  umbralWhoosh: 22,              // u/frame de la mano: lo mismo que el smear
};

// Golpes de cámara: número (pop) y los dos aterrizajes sobre los acentos.
export const impactos = (P, acentos) => {
  const bs = beatsB(P, acentos);
  const at = bs.slice(-2).map((b) => b.frameIn + (b.anticipacion || 0) + CANALES.raiz.lag + b.dur);
  return [...CINE.impactos, { f: at[0], a: 4, tipo: "acento" }, { f: at[1], a: 14, tipo: "impacto" }];
};

// Sacudida: senos sembrados que caen en ~6 frames. Función pura del frame.
export const sacudida = (frame, imps) => {
  let x = 0;
  let y = 0;
  for (const [i, im] of imps.entries()) {
    const t = frame - im.f;
    if (t < 0 || t > 18) continue;
    const k = im.a * Math.exp(-t / 5);
    x += k * Math.sin(1.9 * t + hash(i, 3) * 6.28);
    y += k * Math.cos(2.6 * t + hash(i, 7) * 6.28);
  }
  return [x, y];
};

// Cámara del frame para una capa de profundidad k.
export const camara = (frame, k, imps) => {
  const u = EASE.inOutSine(Math.min(1, frame / (CINE.duracion - 1)));
  const z = CINE.push[0] + (CINE.push[1] - CINE.push[0]) * u;
  // mientras camina, la cámara se desliza tras él; luego se queda
  const xT = ESCB.entrada + distanciaB(frame) * (ESCB.tadeoAlto / 1000);
  const pan = -CINE.panSigue * (xT - ESCB.parada);
  const [sx, sy] = sacudida(frame, imps);
  return { escala: 1 + (z - 1) * k, x: pan * k + sx * k, y: sy * k };
};
