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
export const CORRER3 = { S: 440, alto: 78, bob: 28, cadera: -87, hombro: -88, apoyo: 0.36, lean: 10, brazo: 1.6, mano: "puno" };
export const caminar3 = (base, d, dBrazos = d, c = CAMINAR3) => {
  const ap = c.apoyo || 0.5;
  const L = pie(d, 0.5, c.S, c.alto, ap);
  const R = pie(d, 0, c.S, c.alto, ap);
  const u = d / c.S;
  const fase = 2 * Math.PI * u;
  const bob = c.bob * (1 - Math.cos(2 * fase)) / 2;
  const p = JSON.parse(JSON.stringify(base));
  // la cadera lidera: gira con el paso; el pecho contrarresta medio tiempo después
  p.raiz = { x: 0, y: bob, rot: 3 * Math.sin(fase) };
  // en perfil, lomo/pecho positivos = el torso se inclina hacia delante (+x): correr
  p.lomo = -1.5 * Math.sin(fase + 0.6) + (c.lean || 0) * 0.4;
  p.pecho = -2 - 2 * Math.sin(fase + 1.2) + (c.lean || 0) * 0.6;
  p.squash = 1 - 0.025 * Math.cos(2 * fase);
  p.piernas = {
    I: { obj: [c.cadera + L.x - d, 90 + L.y], codo: 1, pie: swapPie(L) },
    D: { obj: [c.cadera + R.x - d, 90 + R.y], codo: 1, pie: swapPie(R) },
  };
  // brazos en oposición (el lejano va con el pie cercano)
  // counter-swing: cada brazo va CONTRA su pierna (el lejano con la cercana), en
  // arco: adelante sube y dobla el codo, atrás se estira
  const Lb = pie(dBrazos, 0.5, c.S, c.alto, ap);
  const Rb = pie(dBrazos, 0, c.S, c.alto, ap);
  const brazo = (q, dd) => {
    const fx = (q.x - dd) / (c.S / 4); // −1 atrás … +1 adelante
    const amp = (c.brazo || BRAZO.amp) * (CAMINAR3.S / 4);
    return { obj: [c.hombro + amp * fx, (c.lean ? 420 : 360) + bob + BRAZO.alza * Math.max(0, fx) ** 2 - 10 * Math.max(0, -fx)], codo: 1, guante: c.mano || "relajada", giro: -40 + 25 * fx };
  };
  p.brazos = { I: brazo(Rb, dBrazos), D: brazo(Lb, dBrazos) };
  p.cabeza = { ...p.cabeza, tilt: 1.5 * Math.sin(2 * fase + 0.6) };
  p.cola.deltas = p.cola.deltas.map((v, i) => v + 6 * Math.sin(2 * fase - 1 - i * 0.7));
  return { pose: p, pies: { L, R } };
};
export const CAM3 = { duracion: 60, entrada: -260, salida: 1340 };
export const distanciaCam = (frame, sPx) => ((CAM3.salida - CAM3.entrada) / sPx) * EASE.inOutSine(dos(frame) / (CAM3.duracion - 1));

// ------------------------------------------------------------ Fase B: escena de prueba completa
// entra caminando de perfil → se para y gira a frente → ve el «$35» → anticipa →
// sorpresa → recula en «dólares» → desplome en «vez» → moving hold. Sin cortes.
export const ESCB = {
  duracion: 200, voz: 80, numeroIn: 56, finAndar: 40,
  entrada: -300, parada: 560, tadeoAlto: 1130, sueloY: 1880,
  camara: { de: 1, a: 1.06, cx: 468, cy: 1000 },
  centroPerfil: -85, // u: el cuerpo de perfil está 85 u a la izquierda del punto medio de los pies
};
const S_B = ESCB.tadeoAlto / 1000;
export const distanciaB = (frame) => {
  const f = Math.min(dos(frame), ESCB.finAndar);
  return ((ESCB.parada - ESCB.entrada) / S_B) * EASE.out(f / ESCB.finAndar);
};
const conVista = (p, vista, extra = {}) => ({ ...JSON.parse(JSON.stringify(p)), ...extra, vista });
export const beatsB = (P, acentos) => {
  const base = { ...P.neutro, id: "perfil", cola: { deltas: [-6, 4, 6, 4] } };
  const finPaso = { ...caminar3(base, distanciaB(ESCB.finAndar), distanciaB(ESCB.finAndar - 4)).pose, vista: "perfil", id: "fin_paso" };
  // breakdown del giro: cuerpo ya de frente, cabeza aún girada (falso 3/4), brazos sueltos
  const giro = conVista(P.neutro, "frente", { id: "giro", cabeza: { tilt: 4, dx: 0, dy: 0, gira: 0.55 }, mirada: "der" });
  const a1 = ESCB.voz + acentos[0];
  const a2 = ESCB.voz + acentos[1];
  const b = [
    { pose: finPaso, frameIn: 0, dur: 2 },
    { pose: giro, frameIn: 40, dur: 4, curva: "out" },
    { pose: conVista(P.neutro, "frente"), frameIn: 46, dur: 6, curva: "outBack" },
    { pose: conVista(P.mirar, "frente"), frameIn: 58, dur: 4, curva: "out" },
    { pose: conVista(P.anticipacion, "frente"), frameIn: 64, dur: 6 },
    { pose: conVista(P.sorpresa, "frente"), frameIn: 72, dur: 8, curva: "extremo" },
    { pose: conVista(P.recula, "frente"), frameIn: a1 - 6 - 2, dur: 6, curva: "outBack" },
    { pose: conVista(P.desplome, "frente"), frameIn: a2 - 4 - 12 - 2, dur: 12, anticipacion: 4, curva: "extremo" },
  ];
  validar(b);
  return b;
};
export const estadoB = (P, acentos, frame) => {
  const f = dos(frame);
  let r;
  let x;
  let pies = null;
  if (f < ESCB.finAndar) {
    const base = { ...P.neutro, id: "perfil", cola: { deltas: [-6, 4, 6, 4] } };
    const d = distanciaB(f);
    const c = caminar3(base, d, distanciaB(Math.max(0, f - 4)));
    r = { pose: { ...c.pose, vista: "perfil" }, progreso: null, beat: -1 };
    x = ESCB.entrada + d * S_B;
    pies = { L: x + c.pose.piernas.I.obj[0] * S_B, R: x + c.pose.piernas.D.obj[0] * S_B, faseL: c.pies.L.fase, faseR: c.pies.R.fase };
  } else {
    r = resolver(beatsB(P, acentos), frame, 5);
    r.pose.vista = beatsB(P, acentos)[r.beat].pose.vista === "perfil" || (r.beat === 1 && r.progreso.raiz < 0.5) ? "perfil" : "frente";
    // al pasar a frente el cuerpo se centra sobre los pies: se corre lo que estaba corrido de perfil
    x = ESCB.parada + (r.pose.vista === "frente" ? ESCB.centroPerfil * S_B : 0);
  }
  const cam = ESCB.camara;
  return {
    ...r, x, y: ESCB.sueloY, alto: ESCB.tadeoAlto, pies,
    camara: mezcla(cam.de, cam.a, EASE.inOutSine(frame / (ESCB.duracion - 1))),
    numero: frame >= ESCB.numeroIn ? EASE.outBack(Math.min(1, (frame - ESCB.numeroIn) / 8)) : 0,
  };
};
