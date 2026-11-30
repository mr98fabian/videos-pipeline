// Pizarra KoreX (Misión 0001, Fase 3): la capa de EXPLICACIÓN del mix.
// Los cálculos se escriben trazo a trazo al ritmo de la voz: cada elemento
// arranca en el startMs de la palabra que lo nombra (words.json del TTS, la
// misma fuente que el karaoke). Misma paleta del sistema: marcador INK sobre
// PAPER; DEBT solo en la X del gesto «mito → X → verdad».
// La geometría vive en pizarra/trazo.mjs (JS puro, determinista por semilla).
import React, { useMemo } from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { DEBT, INK, PAPER, tone } from "./tokens";
import { BoilDefs, FilmGrain } from "./texture";
import { KxCaptions } from "./KxCaptions";
import { boardAt, markerAt, prepareBoard } from "./pizarra/trazo.mjs";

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

// Sprite del rotulador (Fase 4, crítica F3 #2): la punta en (0,0) y el cuerpo
// hacia abajo a la derecha (mano derecha), así nunca sale por arriba de la zona
// segura. Levantado: se separa del papel y deja una sombra corta en la punta.
export const MARCADOR_ANG = 52; // grados bajo la horizontal
export const Marcador = ({ m }) => {
  if (!m) return null;
  const up = m.down ? 0 : 1;
  return (
    <g transform={`translate(${m.x} ${m.y})`} opacity={m.a ?? 1}>
      {up ? <ellipse cx={0} cy={2} rx={7} ry={3} fill={tone(0.25)} /> : null}
      <g transform={`translate(${up * 8} ${up * -14}) rotate(${MARCADOR_ANG})`}>
        <path d="M0 0 L16 -6 L16 6 Z" fill={INK} />
        <rect x={16} y={-12} width={118} height={24} rx={5} fill={PAPER} stroke={INK} strokeWidth={4} />
        <rect x={16} y={-12} width={30} height={24} rx={4} fill={INK} />
        <line x1={60} y1={-4} x2={126} y2={-4} stroke={INK} strokeWidth={3} strokeLinecap="round" />
      </g>
    </g>
  );
};

// offsetMs: dentro de un <Sequence> el frame es local; el tablero vive en tiempo global.
export const Pizarra = ({ elements, seed, conMarcador = true, offsetMs = 0 }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const board = useMemo(() => prepareBoard(elements, seed), [elements, seed]);
  const ms = (frame / fps) * 1000 + offsetMs;
  const items = boardAt(board, ms);
  const m = conMarcador ? markerAt(board, ms) : null;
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
      <Marcador m={m} />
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
