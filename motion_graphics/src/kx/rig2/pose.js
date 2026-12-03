// Rig v2 de Tadeo (misión A, Fase 0): la Pose es DATO (biblia.json) y este
// módulo la traduce al estado que dibuja el cuerpo por piezas (tadeo/partes.jsx).
// Función pura: misma pose → mismo estado → mismo píxel.
import BIBLIA from "./biblia.json";
import { EXPRESIONES as EXPR_V1, MIRADAS } from "../tadeo/poses.js";
import { squash } from "../tadeo/acting.js";

export { BIBLIA };
export const EXPRESIONES = { ...EXPR_V1, ...BIBLIA.expresiones_nuevas };
export const VISEMAS = BIBLIA.visemas;
export const MANOS = BIBLIA.manos;
export const PIES = BIBLIA.pies;
export const POSES = BIBLIA.poses;
export const VISTAS = BIBLIA.vistas;

const brazo = (a) => ({
  mano: a.target, curva: a.bend, guante: MANOS[a.handSwap].guante, giro: a.handRot || 0, capa: a.layer || "delante",
});

// pose: un objeto Pose de biblia.json (o uno con la misma forma).
// over: {mouth, expression, parpadeo} para el lip-sync y el parpadeo encima de la pose.
export const poseAEst = (pose, over = {}) => {
  const sq = squash(pose.torsoSquash ?? 1);
  const e = EXPRESIONES[over.expression || pose.expression];
  if (!e) throw new Error(`expresión desconocida: ${over.expression || pose.expression}`);
  const vKey = over.mouth !== undefined ? over.mouth : pose.mouth;
  const vis = vKey ? VISEMAS[vKey] : null;
  if (vKey && !vis) throw new Error(`visema desconocido: ${vKey}`);
  const mir = MIRADAS[pose.head.look] || MIRADAS.camara;
  const vista = VISTAS[pose.head.view] || VISTAS.frente;
  const blink = over.parpadeo || 0;
  return {
    torso: { inclina: pose.torsoLean || 0, sy: sq.sy, sx: sq.sx },
    piernas: {
      apertura: 1, flexion: 0, pieI: 12, pieD: 12, salto: pose.root.y || 0,
      // los objetivos de los pies son ABSOLUTOS (suelo = 0): el salto sube el cuerpo, no el pie
      objI: [pose.legL.target[0], pose.legL.target[1] - (pose.root.y || 0)],
      objD: [pose.legR.target[0], pose.legR.target[1] - (pose.root.y || 0)],
      pieSwapI: PIES[pose.legL.footSwap], pieSwapD: PIES[pose.legR.footSwap],
    },
    cabeza: {
      inclina: pose.head.tilt || 0, gira: vista.gira + mir.gira, dx: pose.head.dx || 0, dy: pose.head.dy || 0,
      sy: sq.cabezaSy, sx: sq.cabezaSx,
    },
    mechon: 0,
    brazoI: brazo(pose.armL),
    brazoD: brazo(pose.armR),
    cola: { rizo: pose.tail.rizo, alza: pose.tail.alza },
    orejas: { i: pose.ears.i, d: pose.ears.d },
    mirada: { x: mir.x, y: mir.y },
    cara: {
      ...e,
      parpadoI: Math.max(e.parpadoI, blink), parpadoD: Math.max(e.parpadoD, blink),
      boca: vis ? vis.boca : e.boca, mandibula: vis ? vis.mandibula : e.mandibula,
    },
    extra: null,
  };
};
