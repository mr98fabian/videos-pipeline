// Eventos de sonido de la escena de cine (Fase C), calculados del propio rig:
//   whoosh  = arranque de un movimiento rápido de mano o pie (cruza el umbral del smear)
//   pop     = el «$35» aparece          impacto/acento = aterrizajes de pose sobre la voz
//   node src/kx/rig3/eventos3.mjs  →  JSON por stdout
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { registrarExpresiones } from "./actuacion.js";
import { ESCB, estadoB } from "./logica3.js";
import { CINE, impactos } from "./camara3.js";
import { PIEL_FRENTE, VISTA_FRENTE, armar, pielPerfil, vistaPerfil } from "./rig.js";

const aqui = dirname(fileURLToPath(import.meta.url));
const leer = (p) => JSON.parse(readFileSync(join(aqui, p), "utf-8"));
registrarExpresiones(leer("../rig2/biblia.json").expresiones_nuevas);
const CORR = leer("correctivos.json").correctivos;
VISTA_FRENTE.correctivos = CORR;
VISTA_FRENTE.ajustes = leer("pesos.json").ajustes;
const VIS = leer("../rig2/vistas.json");
const VP = { ...vistaPerfil(VIS.perfil), correctivos: CORR };
const PP = pielPerfil(VIS.perfil);
const P = leer("poses3.json").poses;
const AC = leer("../rig2/frase_cues.json").acentos;

const geo = (st) => (st.pose.vista === "perfil" ? armar(VP, PP, st.pose) : armar(VISTA_FRENTE, PIEL_FRENTE, st.pose));
const vel = [];
for (let f = 2; f < ESCB.duracion; f += 2) {
  const a = estadoB(P, AC, f - 2);
  const b = estadoB(P, AC, f);
  if (a.pose.vista !== b.pose.vista) { vel.push({ f, v: 0 }); continue; }
  const ga = geo(a);
  const gb = geo(b);
  const dx = (b.x - a.x) / (b.alto / 1000);
  let v = 0;
  for (const l of ["I", "D"]) {
    const p0 = ga.brazos[l].W;
    const p1 = gb.brazos[l].W;
    v = Math.max(v, Math.hypot(p1[0] + dx - p0[0], p1[1] - p0[1]) / 2);
  }
  vel.push({ f, v });
}
// un whoosh por arranque de una ACCIÓN (ya parado, de frente): cruce hacia arriba del
// umbral, nunca dos a menos de 10 frames y nunca pisando un golpe (±4): menos es más
const imps = impactos(P, AC);
const whoosh = [];
for (let i = 1; i < vel.length; i++) {
  const f = vel[i].f - 2;
  if (vel[i].f < ESCB.finAndar || !(vel[i].v >= CINE.umbralWhoosh && vel[i - 1].v < CINE.umbralWhoosh)) continue;
  if (whoosh.length && f - whoosh[whoosh.length - 1] < 10) continue;
  if (imps.some((im) => Math.abs(im.f - f) <= 4)) continue;
  whoosh.push(f);
}
process.stdout.write(JSON.stringify({
  fps: 30, duracion: ESCB.duracion, voz: ESCB.voz,
  eventos: [...whoosh.map((f) => ({ f, tipo: "whoosh" })), ...imps.map((i) => ({ f: i.f, tipo: i.tipo === "pop" ? "pop" : "impact", ganancia: i.tipo === "impacto" ? 1 : 0.5 }))]
    .sort((a, b) => a.f - b.f),
  velocidad_max: Math.max(...vel.map((x) => x.v)),
}));
