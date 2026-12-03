// Mide el rig v2 sin dibujar (node puro): patinaje, en dos, holds, anticipación,
// follow-through y determinismo de la lógica. Lo llama kx_rig2.py y los tests.
//   node src/kx/rig2/medir.mjs   →  JSON por stdout
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { ANTICIPA, HOLD, SIGUE, validarBeats } from "./timeline.js";
import { ACCIONES, CLIPS, andar, clip, lineaDe, parpadeos } from "./clips.js";
import { ESCENA, beatsReaccion, estadoEscena } from "./escenaPrueba.js";
import { EASE } from "./mates.js";

const aqui = dirname(fileURLToPath(import.meta.url));
const B = JSON.parse(readFileSync(join(aqui, "biblia.json"), "utf-8"));
const CUES = JSON.parse(readFileSync(join(aqui, "frase_cues.json"), "utf-8"));
const P = B.poses;

// Patinaje en la escena: en cada tramo de apoyo, cuánto se mueve el pie en el mundo (px).
const patinaje = () => {
  const tramos = { L: [], R: [] };
  let actual = { L: null, R: null };
  for (let f = 0; f < ESCENA.finAndar; f += 2) {
    const st = estadoEscena(P, CUES.cues, f);
    for (const k of ["L", "R"]) {
      const enApoyo = st.pies[`fase${k}`] === "apoyo";
      if (enApoyo) {
        if (!actual[k]) actual[k] = [];
        actual[k].push(st.pies[k]);
      } else if (actual[k]) {
        tramos[k].push(actual[k]);
        actual[k] = null;
      }
    }
  }
  for (const k of ["L", "R"]) if (actual[k]) tramos[k].push(actual[k]);
  const desv = [];
  for (const k of ["L", "R"]) for (const t of tramos[k]) if (t.length > 1) desv.push(Math.max(...t) - Math.min(...t));
  return { tramos: desv.length, max_px: desv.length ? Math.max(...desv) : null };
};

// Patinaje del ciclo puro de caminar y correr (en u), muestreado fino.
const patinajeCiclo = (modo) => {
  let max = 0;
  for (const o of [0, 0.5]) {
    let ancla = null;
    for (let d = 0; d < 1200; d += 3) {
      const a = andar(P.caminar_contacto, d, modo);
      const q = o === 0 ? a.pies.R : a.pies.L;
      const mundo = d + (o === 0 ? a.pose.legR.target[0] : a.pose.legL.target[0]);
      if (q.fase === "apoyo") {
        if (ancla === null) ancla = mundo;
        max = Math.max(max, Math.abs(mundo - ancla));
        if (Math.abs(a.pose[o === 0 ? "legR" : "legL"].target[1] - 90) > 1e-9) max = Infinity; // el pie no se despega
      } else ancla = null;
    }
  }
  return max;
};

// En dos: el frame impar es idéntico al par anterior.
const enDos = () => {
  let rotos = 0;
  for (let f = 0; f < ESCENA.duracion - 1; f += 2) {
    const a = JSON.stringify(estadoEscena(P, CUES.cues, f).pose);
    const b = JSON.stringify(estadoEscena(P, CUES.cues, f + 1).pose);
    if (a !== b) rotos++;
  }
  return rotos;
};

const determinista = () => {
  for (let f = 0; f < ESCENA.duracion; f += 7) {
    if (JSON.stringify(estadoEscena(P, CUES.cues, f)) !== JSON.stringify(estadoEscena(P, CUES.cues, f))) return false;
  }
  return true;
};

const beats = beatsReaccion(P);
validarBeats(beats);
for (const n of Object.keys(ACCIONES)) validarBeats(lineaDe(P, n));
const clips = {};
for (const n of CLIPS) clips[n] = JSON.stringify(clip(P, n, 37)) === JSON.stringify(clip(P, n, 37));
const parp = parpadeos(900, 3);
const gaps = parp.slice(1).map((t, i) => t - parp[i]);

process.stdout.write(JSON.stringify({
  patinaje_escena: patinaje(),
  patinaje_ciclo_u: { caminar: patinajeCiclo("caminar"), correr: patinajeCiclo("correr") },
  frames_rotos_en_dos: enDos(),
  determinista: determinista(),
  clips_puros: clips,
  beats: beats.map((b) => ({ pose: b.pose.id, frameIn: b.frameIn, dur: b.dur, easing: b.easing, anticipation: b.anticipation || 0, settle: b.settle })),
  anticipacion: ANTICIPA, hold: HOLD, sigue_lag: Object.fromEntries(Object.entries(SIGUE).map(([k, v]) => [k, v.lag])),
  parpadeo_gaps: [Math.min(...gaps), Math.max(...gaps)],
  easings: Object.keys(EASE),
}));
