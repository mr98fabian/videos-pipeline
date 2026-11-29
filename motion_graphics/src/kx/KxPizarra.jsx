// Pizarra KoreX (Misión 0001, Fase 3): la capa de EXPLICACIÓN del mix.
// Los cálculos se escriben trazo a trazo al ritmo de la voz: cada elemento
// arranca en el startMs de la palabra que lo nombra (words.json del TTS, la
// misma fuente que el karaoke). Misma paleta del sistema: marcador INK sobre
// PAPER; DEBT solo en la X del gesto «mito → X → verdad».
// La geometría vive en pizarra/trazo.mjs (JS puro, determinista por semilla).
import React, { useMemo } from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { DEBT, PAPER, tone } from "./tokens";
import { BoilDefs, FilmGrain } from "./texture";
import { KxCaptions } from "./KxCaptions";
import { boardAt, prepareBoard } from "./pizarra/trazo.mjs";

// Lo ya explicado baja a este punto de la recta INK→PAPER (fracción de INK).
export const PIZARRA_TONO_EXPLICADO = 0.4;

const hexRgb = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
const mix = (a, b, f) => {
  const A = hexRgb(a), B = hexRgb(b);
  const c = A.map((v, i) => Math.round(v + (B[i] - v) * f));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
};

const colorOf = (it) => {
  if (it.ink === "debt") return mix(DEBT, PAPER, it.fade * 0.5);
  return tone(1 - it.fade * (1 - PIZARRA_TONO_EXPLICADO));
};

export const Pizarra = ({ elements, seed }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const board = useMemo(() => prepareBoard(elements, seed), [elements, seed]);
  const items = boardAt(board, (frame / fps) * 1000);
  return (
    <svg width={width} height={height} style={{ position: "absolute", left: 0, top: 0 }}>
      <BoilDefs id="kx-pizarra-boil" scale={1.6} />
      <g filter="url(#kx-pizarra-boil)">
        {items.map((it) => (
          <g key={it.id} fill={colorOf(it)}>
            {it.paths.map((d, j) => (
              <path key={j} d={d} />
            ))}
          </g>
        ))}
      </g>
    </svg>
  );
};

// Composición de prueba: el tramo de pizarra del piloto del sobregiro.
export const KxPizarraPrueba = ({ voice, elements, seed, captions }) => (
  <AbsoluteFill style={{ background: PAPER }}>
    {voice ? <Audio src={staticFile(voice)} /> : null}
    <Pizarra elements={elements} seed={seed} />
    <KxCaptions captions={captions} />
    <FilmGrain />
  </AbsoluteFill>
);
