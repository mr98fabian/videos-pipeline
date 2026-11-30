// Disposición de las plantillas KoreX (Misión 0001, Fase 4, A4-A5).
// JS puro, sin React: lo usan las plantillas, el driver (cajas para el gate) y
// los tests (node, sin npm). Dos cosas viven aquí y solo aquí:
//   SITIOS → dónde pone cada plantilla a Tadeo (pies x, y y escala).
//   ROJO   → dónde puede haber rojo DEBT en cada plantilla.
// comprobarRojo() falla si un rectángulo rojo toca la caja de Tadeo + 24 px.
import { SAFE } from "../tokens.js";
import { POSES, RIG, cajaU, geometria, tadeoBox } from "../tadeo/poses.js";

export const MARGEN_ROJO = 24; // px alrededor de la caja de Tadeo sin rojo (A8 de la Fase 2)

// Poses con lámina aprobada (misión 0006): las únicas que dibujan las plantillas.
export const POSES_APROBADAS = ["decidido", "confundido", "orgulloso", "explicando", "asombro"];
// Una pose del guion sin lámina cae a la aprobada de acting más parecida.
// Declarado, nunca en silencio: un término fuera de esta tabla es error.
export const POSE_CERCANA = {
  neutro: "explicando", estafado: "confundido", grito: "asombro", senalando: "explicando",
  triunfo: "orgulloso", codicia: "orgulloso", bolsillos: "confundido", picaro: "orgulloso", pensando: "confundido",
};
export const poseAprobada = (pose) => {
  if (POSES_APROBADAS.includes(pose)) return pose;
  if (POSE_CERCANA[pose]) return POSE_CERCANA[pose];
  throw new Error(`plantillas: pose «${pose}» fuera de la biblioteca`);
};

// Cabe el beat (×1,12) en todos los sitios: los tests lo comprueban con las
// manos rebasando ×1,25 (ACENTO).
// Los pies quedan en y = 1220, encima de la franja del karaoke (y 1240-1480):
// el karaoke nunca se lee sobre las piernas de Tadeo.
export const SITIOS = {
  hook: { x: 492, y: 1225, escala: 1.08, poses: POSES_APROBADAS },
  tadeo: { x: 504, y: 1225, escala: 1.24, poses: POSES_APROBADAS },
  heroe: { x: 730, y: 1220, escala: 0.44, poses: ["asombro"] },
  cierre: { x: 492, y: 1225, escala: 1.08, poses: POSES_APROBADAS },
};

// Texto de las plantillas (px). El hook y el cierre escriben la misma tarjeta.
// La promesa a 72 px en ≤ 3 líneas (a 96 rebasaba la zona segura por arriba).
export const HOOK_TEXT = { top: SAFE.top + 16, height: 232, size: 72 };
export const HERO = { labelTop: SAFE.top + 24, numTop: SAFE.top + 92, numH: 240, label: SAFE.top + 340 };
export const GIRO_TEXT = { pad: 64 };
export const CTA = { top: SAFE.top + 20, height: 76, desde: 0.7, hasta: 0.9 };

// Rectángulos donde la plantilla pinta DEBT ({x, y, w, h}).
export const ROJO = {
  heroe: [{ x: SAFE.left, y: HERO.numTop, w: SAFE.width, h: HERO.numH }],
};

export const cajaTadeo = (sitio, pose, beat = false) => {
  const s = SITIOS[sitio];
  const b = tadeoBox(pose, s.x, s.y, s.escala * (beat ? RIG.beatEscala : 1));
  return { x: b.x - MARGEN_ROJO, y: b.y - MARGEN_ROJO, w: b.w + 2 * MARGEN_ROJO, h: b.h + 2 * MARGEN_ROJO };
};

const toca = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

// rojos: rectángulos de la escena; tadeos: [{sitio, pose, beat}].
export const comprobarRojo = (rojos, tadeos) => {
  for (const t of tadeos) {
    const c = cajaTadeo(t.sitio, t.pose, t.beat);
    for (const r of rojos) {
      if (toca(r, c)) throw new Error(`plantillas: rojo DEBT dentro de la caja de Tadeo + ${MARGEN_ROJO} px (${t.sitio}/${t.pose})`);
    }
  }
  return true;
};

// Caja del rebote (A5): manos extendidas ×acentoRebase desde el hombro + radio
// del guante, cuerpo a ×1,12 de beat, en el sitio de la plantilla. Píxeles.
export const cajaRebote = (sitio, pose) => {
  const st = SITIOS[sitio];
  const p = POSES[pose];
  const g = geometria(p);
  const [x0, y0, x1, y1] = cajaU(p);
  const xs = [x0, x1], ys = [y0, y1];
  const r = RIG.guante.radio;
  for (const l of ["I", "D"]) {
    const { hombro: [hx, hy], mano: [mx, my] } = g.brazos[l];
    const ox = hx + (mx - hx) * RIG.acentoRebase, oy = hy + (my - hy) * RIG.acentoRebase;
    xs.push(ox - r, ox + r);
    ys.push(oy - r, oy + r);
  }
  const s = (RIG.pantalla.alto / RIG.alto) * st.escala * RIG.beatEscala;
  return { x0: st.x + Math.min(...xs) * s, x1: st.x + Math.max(...xs) * s, y0: st.y - Math.max(...ys) * s, y1: st.y - Math.min(...ys) * s };
};

export const layoutJSON = () => ({
  safe: SAFE, margen: MARGEN_ROJO, sitios: SITIOS, rojo: ROJO,
  rebote: Object.fromEntries(Object.entries(SITIOS).map(([k, s]) => [k, Object.fromEntries(s.poses.map((p) => [p, cajaRebote(k, p)]))])),
  cajas: Object.fromEntries(Object.entries(SITIOS).map(([k, s]) => [k, Object.fromEntries(s.poses.map((p) => [p, [cajaTadeo(k, p), cajaTadeo(k, p, true)]]))])),
});
