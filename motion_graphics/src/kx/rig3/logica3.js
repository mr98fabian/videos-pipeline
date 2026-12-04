// Prototipo del rig v3 (Fase A): idle → sorpresa → desplome, con los cambios de
// pose sobre los acentos del narrador, y la tira de caminar de perfil.
// Lógica PURA (sin React ni JSON): la miden los tests con node.
import { EASE, dos, mezcla } from "../rig2/mates.js";
import { pie } from "../rig2/clips.js";
import { resolver, validar } from "./actuacion.js";

export const ESC3 = {
  duracion: 170, ancho: 1080, alto: 1920,
  tadeoAlto: 1130, sueloY: 1880, x: 468,
  numeroIn: 30, numero: "$35", voz: 56,
  camara: { de: 1, a: 1.06, cx: 468, cy: 1000 },
  // número en la franja alta de la zona segura; Tadeo centrado debajo: nunca se tocan
  numeroCaja: { left: 48, top: 288, width: 840, height: 260 },
};

// acentos: frames desde el inicio del audio (frase_cues.json → acentos).
export const beatsProto = (P, acentos) => {
  const a1 = ESC3.voz + acentos[0];
  const a2 = ESC3.voz + acentos[1];
  const b = [
    { pose: P.neutro, frameIn: 0, dur: 2 },
    { pose: P.mirar, frameIn: 32, dur: 4, curva: "out" },
    { pose: P.anticipacion, frameIn: 38, dur: 6 },
    { pose: P.sorpresa, frameIn: 46, dur: 8, curva: "extremo" },
    // los cambios de pose CAEN en el acento: la cadera (lag 2) llega justo ahí
    { pose: P.recula, frameIn: a1 - 6 - 2, dur: 6, curva: "outBack" },
    { pose: P.desplome, frameIn: a2 - 4 - 12 - 2, dur: 12, anticipacion: 4, curva: "extremo" },
  ];
  validar(b);
  return b;
};

export const estadoProto = (P, acentos, frame) => {
  const r = resolver(beatsProto(P, acentos), frame, 5);
  const cam = ESC3.camara;
  return {
    ...r,
    x: ESC3.x, y: ESC3.sueloY, alto: ESC3.tadeoAlto,
    camara: mezcla(cam.de, cam.a, EASE.inOutSine(frame / (ESC3.duracion - 1))),
    numero: frame >= ESC3.numeroIn ? EASE.outBack(Math.min(1, (frame - ESC3.numeroIn) / 8)) : 0,
  };
};

// ------------------------------------------------------------ caminar de perfil por distancia
export const CAMINAR3 = { S: 300, alto: 44, bob: 16, cadera: -87, hombro: -88 };
const swapPie = (q) => {
  if (q.fase === "apoyo") return q.fr < 0.15 ? "talon" : q.fr > 0.75 ? "punta" : "plantado";
  return q.fr < 0.3 ? "punta" : q.fr > 0.75 ? "talon" : "colgando";
};
// base: una pose v3 de perfil (cabeza, cara, cola). d en u.
// dBrazos: la distancia de 4 frames antes (los brazos van con 4 frames de retraso).
export const BRAZO = { amp: 1.15, alza: 46, lag: 4 };
export const caminar3 = (base, d, dBrazos = d) => {
  const c = CAMINAR3;
  const L = pie(d, 0.5, c.S, c.alto);
  const R = pie(d, 0, c.S, c.alto);
  const u = d / c.S;
  const fase = 2 * Math.PI * u;
  const bob = c.bob * (1 - Math.cos(2 * fase)) / 2;
  const p = JSON.parse(JSON.stringify(base));
  // la cadera lidera: gira con el paso; el pecho contrarresta medio tiempo después
  p.raiz = { x: 0, y: bob, rot: 3 * Math.sin(fase) };
  p.lomo = -1.5 * Math.sin(fase + 0.6);
  p.pecho = -2 - 2 * Math.sin(fase + 1.2);
  p.squash = 1 - 0.025 * Math.cos(2 * fase);
  p.piernas = {
    I: { obj: [c.cadera + L.x - d, 90 + L.y], codo: 1, pie: swapPie(L) },
    D: { obj: [c.cadera + R.x - d, 90 + R.y], codo: 1, pie: swapPie(R) },
  };
  // brazos en oposición (el lejano va con el pie cercano)
  // counter-swing: cada brazo va CONTRA su pierna (el lejano con la cercana), en
  // arco: adelante sube y dobla el codo, atrás se estira
  const Lb = pie(dBrazos, 0.5, c.S, c.alto);
  const Rb = pie(dBrazos, 0, c.S, c.alto);
  const brazo = (q, dd) => {
    const fx = (q.x - dd) / (c.S / 4); // −1 atrás … +1 adelante
    return { obj: [c.hombro + BRAZO.amp * (c.S / 4) * fx, 360 + bob + BRAZO.alza * Math.max(0, fx) ** 2 - 10 * Math.max(0, -fx)], codo: 1, guante: "relajada", giro: -40 + 25 * fx };
  };
  p.brazos = { I: brazo(Rb, dBrazos), D: brazo(Lb, dBrazos) };
  p.cabeza = { ...p.cabeza, tilt: 1.5 * Math.sin(2 * fase + 0.6) };
  p.cola.deltas = p.cola.deltas.map((v, i) => v + 6 * Math.sin(2 * fase - 1 - i * 0.7));
  return { pose: p, pies: { L, R } };
};
export const CAM3 = { duracion: 60, entrada: -260, salida: 1340 };
export const distanciaCam = (frame, sPx) => ((CAM3.salida - CAM3.entrada) / sPx) * EASE.inOutSine(dos(frame) / (CAM3.duracion - 1));
