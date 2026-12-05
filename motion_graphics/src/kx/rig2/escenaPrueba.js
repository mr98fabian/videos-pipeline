// Escena de prueba del rig v2 (misión A): lógica PURA, sin React ni JSON, para que
// node la mida en los tests (patinaje, holds, determinismo). Escena.jsx la dibuja.
//   0-44    entra caminando de perfil (por distancia: pies plantados)
//   44-66   se para: perfil → 3/4 → frente, asienta
//   60      aparece el número héroe
//   66-120  anticipación → sorpresa (stretch, orejas arriba) → desplome (squash, slump) → hold 12
//   118-    el NARRADOR dice la frase (qw_korex, en off); Tadeo no habla (D2, Fabian
//           3 dic 2026, STYLE §1): escucha vivo y se encoge en «¿Otra vez?»
import { EASE, dos, mezcla } from "./mates.js";
import { resolver, validarBeats } from "./timeline.js";
import { andar, idle, parpadeo } from "./clips.js";

export const ESCENA = {
  duracion: 195, ancho: 1080, alto: 1920,
  tadeoAlto: 1250, sueloY: 1760,
  entradaX: -380, paradaX: 660, finAndar: 44,
  numeroIn: 60, numero: "$35",
  frase: 118,
  camara: { de: 1, a: 1.06, cx: 600, cy: 900 },
};
const S_PX = ESCENA.tadeoAlto / 1000; // px por u

const conVista = (p, view, extra = {}) => ({ ...JSON.parse(JSON.stringify(p)), ...extra, head: { ...p.head, view, ...(extra.head || {}) } });

export const posesEscena = (P) => {
  const n = P.neutro;
  const perfil = conVista(n, "perfil_der", {
    id: "perfil_andar",
    armL: { ...n.armL, target: [-95, 400], bend: 0.15, handRot: -55 }, armR: { ...n.armR, target: [-70, 395], bend: 0.15, handRot: -55 },
    legL: { target: [-80, 90], footSwap: "plantado" }, legR: { target: [-40, 90], footSwap: "plantado" },
  });
  const tres = conVista(n, "tres_cuartos_der", {
    id: "tres_cuartos_parado",
    armL: { ...n.armL, target: [-175, 395], bend: -0.1 }, armR: { ...n.armR, target: [200, 395], bend: 0.15 },
    legL: { target: [-55, 90], footSwap: "plantado" }, legR: { target: [105, 90], footSwap: "plantado" },
  });
  return { perfil, tres };
};

// Distancia recorrida (u) en el frame, en dos: entra rápido y frena (nunca lineal).
export const distancia = (frame) => {
  const f = Math.min(dos(frame), ESCENA.finAndar);
  const total = (ESCENA.paradaX - ESCENA.entradaX) / S_PX;
  return total * EASE.out(f / ESCENA.finAndar);
};

export const beatsReaccion = (P) => {
  const { perfil, tres } = posesEscena(P);
  // el primer beat es la última pose del caminar: el cambio a la parada no salta
  const finPaso = andar(perfil, distancia(ESCENA.finAndar), "caminar").pose;
  const b = [
    { pose: finPaso, frameIn: 0, dur: 2, easing: "out", settle: 6 },
    { pose: tres, frameIn: 44, dur: 4, easing: "outBack", settle: 6 },
    { pose: P.neutro, frameIn: 54, dur: 4, easing: "outBack", settle: 8 },
    { pose: P.anticipacion, frameIn: 66, dur: 6, easing: "inOut", settle: 6 },
    { pose: P.sorpresa, frameIn: 78, dur: 6, easing: "outBack", settle: 8 },
    { pose: P.desplome, frameIn: 92, dur: 10, easing: "outBack", anticipation: 4, settle: 12 },
  ];
  validarBeats(b);
  return b;
};

// Cues de visema (frame relativo al inicio de la frase).
export const visemaEn = (cues, frame) => {
  const f = dos(frame) - ESCENA.frase;
  if (f < 0) return null;
  let v = null;
  for (const c of cues) if (c.f <= f) v = c.v;
  return v;
};

// Todo lo que la escena necesita en un frame.
export const estadoEscena = (P, cues, frame) => {
  const f = dos(frame);
  const beats = beatsReaccion(P);
  let pose = resolver(beats, f);
  let x = ESCENA.paradaX;
  let pies = null;
  if (f < ESCENA.finAndar) {
    const d = distancia(f);
    const a = andar(posesEscena(P).perfil, d, "caminar");
    pose = a.pose;
    x = ESCENA.entradaX + d * S_PX;
    pies = { L: x + a.pose.legL.target[0] * S_PX, R: x + a.pose.legR.target[0] * S_PX, faseL: a.pies.L.fase, faseR: a.pies.R.fase };
  } else if (f >= 118) {
    // hold vivo: el desplome respira y la cabeza se mueve mientras habla
    pose = idle(pose, f, 7);
  }
  // D2: Tadeo no habla. El lip-sync (visemaEn) queda como capacidad del rig, sin uso aquí.
  if (f >= ESCENA.frase + 54) {
    // «¿Otra vez?»: se encoge un poco más, sin cambiar de pose (orejas y cabeza)
    const k = Math.min(1, (f - ESCENA.frase - 54) / 6);
    const e = k * k * (3 - 2 * k);
    pose = { ...pose, head: { ...pose.head, tilt: pose.head.tilt - 6 * e, dy: (pose.head.dy || 0) - 14 * e },
      ears: { i: pose.ears.i + 10 * e, d: pose.ears.d + 10 * e } };
  }
  const cam = ESCENA.camara;
  return {
    pose, x, y: ESCENA.sueloY, alto: ESCENA.tadeoAlto, pies,
    parpadeo: f >= 60 && f < 118 ? 0 : parpadeo(f, 3, ESCENA.duracion),
    camara: mezcla(cam.de, cam.a, EASE.inOutSine(frame / (ESCENA.duracion - 1))),
    numero: frame >= ESCENA.numeroIn ? EASE.outBack(Math.min(1, (frame - ESCENA.numeroIn) / 8)) : 0,
  };
};
