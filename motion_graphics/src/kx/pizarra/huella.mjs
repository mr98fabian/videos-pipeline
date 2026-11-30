// Huella de la pizarra: recorre todos los frames con el mismo motor que ve
// Remotion y devuelve el sha256 de la geometría + el horario medido.
//   node huella.mjs <props.json> [--seed N]
// Lo usan kx_pizarra.py (evidencia) y tests/test_kx_pizarra.py (CI, sin npm).
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { MANO, boardAt, markerAt, prepareBoard, widthStats } from "./trazo.mjs";

const args = process.argv.slice(2);
const props = JSON.parse(readFileSync(args[0], "utf-8"));
const si = args.indexOf("--seed");
const seed = si >= 0 ? Number(args[si + 1]) : props.seed;
const fps = props.fps || 30;
const frames = props.durationInFrames;

const board = prepareBoard(props.elements, seed);
const h = createHash("sha256");
const hm = createHash("sha256");
const mk = { down: 0, air: 0, off: 0 };
const first = {};
const done = {};
for (let f = 0; f < frames; f++) {
  const ms = (f / fps) * 1000;
  for (const it of boardAt(board, ms)) {
    h.update(`${f}|${it.id}|${it.fade.toFixed(4)}|${it.paths.join("|")}\n`);
    if (it.paths.length && first[it.id] === undefined) first[it.id] = f;
  }
  const m = markerAt(board, ms);
  hm.update(`${f}|${m ? `${m.x},${m.y},${m.down ? 1 : 0},${m.a}` : "-"}
`);
  mk[m ? (m.down ? "down" : "air") : "off"]++;
}
// aire entre trazos de un mismo elemento (debe ser liftMs, sin escalar)
const lifts = board.flatMap((el) => el.sched.slice(1).map((s, j) => s.t0 - el.sched[j].t1)).filter((v) => v > 1e-6);
for (const el of board) done[el.id] = el.endMs;
process.stdout.write(
  JSON.stringify({
    seed,
    frames,
    hash: h.digest("hex"),
    marker_hash: hm.digest("hex"),
    marker_frames: mk,
    lift_ms: { config: MANO.liftMs, n: lifts.length, min: Math.round(Math.min(...lifts) * 100) / 100, max: Math.round(Math.max(...lifts) * 100) / 100 },
    mano_rapida: board.filter((el) => el.scale > MANO.maxScale).map((el) => el.id),
    elements: board.map((el) => ({
      id: el.id,
      startMs: el.startMs,
      firstFrame: first[el.id] ?? null,
      firstFrameMs: first[el.id] === undefined ? null : Math.round((first[el.id] / fps) * 1000),
      endMs: Math.round(done[el.id]),
      strokes: el.strokes.length,
      scale: Math.round(el.scale * 1000) / 1000,
      natural_ms: Math.round(el.natural),
      budget_ms: Number.isFinite(el.budget) ? Math.round(el.budget) : null,
    })),
    width: widthStats(board),
  }),
);
