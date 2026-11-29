// Huella de la pizarra: recorre todos los frames con el mismo motor que ve
// Remotion y devuelve el sha256 de la geometría + el horario medido.
//   node huella.mjs <props.json> [--seed N]
// Lo usan kx_pizarra.py (evidencia) y tests/test_kx_pizarra.py (CI, sin npm).
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { boardAt, prepareBoard, widthStats } from "./trazo.mjs";

const args = process.argv.slice(2);
const props = JSON.parse(readFileSync(args[0], "utf-8"));
const si = args.indexOf("--seed");
const seed = si >= 0 ? Number(args[si + 1]) : props.seed;
const fps = props.fps || 30;
const frames = props.durationInFrames;

const board = prepareBoard(props.elements, seed);
const h = createHash("sha256");
const first = {};
const done = {};
for (let f = 0; f < frames; f++) {
  const ms = (f / fps) * 1000;
  for (const it of boardAt(board, ms)) {
    h.update(`${f}|${it.id}|${it.fade.toFixed(4)}|${it.paths.join("|")}\n`);
    if (it.paths.length && first[it.id] === undefined) first[it.id] = f;
  }
}
for (const el of board) done[el.id] = el.endMs;
process.stdout.write(
  JSON.stringify({
    seed,
    frames,
    hash: h.digest("hex"),
    elements: board.map((el) => ({
      id: el.id,
      startMs: el.startMs,
      firstFrame: first[el.id] ?? null,
      firstFrameMs: first[el.id] === undefined ? null : Math.round((first[el.id] / fps) * 1000),
      endMs: Math.round(done[el.id]),
      strokes: el.strokes.length,
      scale: Math.round(el.scale * 1000) / 1000,
    })),
    width: widthStats(board),
  }),
);
