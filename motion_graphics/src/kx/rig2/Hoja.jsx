// Hoja de contacto de la Biblia de Tadeo (misión A, Fase 0, parada obligatoria):
// 12 expresiones · 9 bocas · 10 poses (cada pose también en silueta negra
// sólida) · 8 manos · 6 pies · vistas de cabeza (decisión pendiente de Fabian).
import React from "react";
import { AbsoluteFill } from "remotion";
import { INK, PAPER } from "../tokens.js";
import { DISPLAY_FAMILY as DISPLAY } from "../fonts";
import { RIG } from "../tadeo/poses.js";
import { CabezaPartes, Guante, Pie, TadeoPartes } from "../tadeo/partes.jsx";
import { BIBLIA, EXPRESIONES, MANOS, PIES, POSES, VISEMAS, poseAEst } from "./pose.js";

export const HOJA = { ancho: 2400, alto: 4300 };
const CABEZA_EST = { inclina: 0, gira: 0, dx: 0, dy: 0, sx: 1, sy: 1 };
const OREJAS0 = { i: 0, d: 0 };
const MIRA0 = { x: 0, y: 0 };
const neutro = POSES.neutro;

const Rotulo = ({ x, y, t, size = 30 }) => (
  <text x={x} y={y} fontFamily={DISPLAY} fontWeight={800} fontSize={size} fill={INK} textAnchor="middle">{t}</text>
);
const Titulo = ({ y, t }) => (
  <text x={40} y={y} fontFamily={DISPLAY} fontWeight={900} fontSize={52} fill={INK}>{t}</text>
);
const SilDefs = ({ id }) => (
  <filter id={id}><feFlood floodColor={INK} /><feComposite in2="SourceAlpha" operator="in" /></filter>
);

// Un Tadeo entero con los pies en (x, y), alto en px.
const Cuerpo = ({ est, x, y, alto, uid, sil = false, root = { x: 0, rot: 0 } }) => {
  const s = alto / RIG.alto;
  return (
    <g filter={sil ? "url(#sil)" : undefined}>
      <g transform={`translate(${x} ${y}) scale(${s} ${-s}) translate(${root.x || 0} 0) rotate(${-(root.rot || 0)})`}>
        <TadeoPartes est={est} uid={uid} />
      </g>
    </g>
  );
};
// Solo la cabeza, centrada en (x, y) (antifaz ≈ y 960 u en el rig).
const Cabeza = ({ cara, x, y, alto, uid, gira = 0 }) => {
  const s = alto / 520;
  return (
    <g transform={`translate(${x} ${y}) scale(${s} ${-s}) translate(0 -900)`}>
      <CabezaPartes cabeza={{ ...CABEZA_EST, gira }} cara={cara} mirada={MIRA0} orejas={OREJAS0} uid={uid} />
    </g>
  );
};

export const KxRig2Hoja = () => {
  const exprs = Object.keys(EXPRESIONES);
  const vis = Object.keys(VISEMAS);
  const poses = Object.keys(POSES);
  const manos = Object.keys(MANOS);
  const pies = Object.keys(PIES);
  const vistas = [["frente", 0], ["3/4 izq (A: paralaje)", -0.6], ["3/4 der (A: paralaje)", 0.6], ["perfil izq (A: rompe)", -1.0]];
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <svg width={HOJA.ancho} height={HOJA.alto}>
        <defs><SilDefs id="sil" /></defs>
        <Titulo y={70} t={`BIBLIA DE TADEO · RIG v2 · ${exprs.length} expresiones`} />
        {exprs.map((k, i) => {
          const cx = 200 + (i % 6) * 400;
          const cy = 300 + Math.floor(i / 6) * 450;
          const est = poseAEst(neutro, { expression: k, mouth: null });
          return (
            <g key={k}>
              <Cabeza cara={est.cara} x={cx} y={cy} alto={330} uid={`e${i}`} />
              <Rotulo x={cx} y={cy + 235} t={k + (BIBLIA.expresiones_nuevas[k] ? " ★" : "")} />
            </g>
          );
        })}
        <Titulo y={1210} t={`${vis.length} BOCAS / VISEMAS (letra Rhubarb)`} />
        {vis.map((k, i) => {
          const cx = 140 + i * 263;
          const cy = 1420;
          const est = poseAEst(neutro, { expression: "sonrisa", mouth: k });
          return (
            <g key={k}>
              <Cabeza cara={est.cara} x={cx} y={cy} alto={235} uid={`v${i}`} />
              <Rotulo x={cx} y={cy + 170} t={`${k} · ${VISEMAS[k].rhubarb || "—"}`} size={26} />
            </g>
          );
        })}
        <Titulo y={1720} t={`${poses.length} POSES · arriba dibujo, abajo silueta negra sólida`} />
        {poses.map((k, i) => {
          const p = POSES[k];
          const est = poseAEst(p);
          const col = i % 5;
          const fila = Math.floor(i / 5);
          const cx = 250 + col * 475;
          const y0 = 2100 + fila * 880;
          return (
            <g key={k}>
              <Cuerpo est={est} x={cx} y={y0} alto={300} uid={`p${i}`} root={p.root} />
              <Cuerpo est={est} x={cx} y={y0 + 410} alto={300} uid={`ps${i}`} sil root={p.root} />
              <Rotulo x={cx} y={y0 + 460} t={k} />
            </g>
          );
        })}
        <Titulo y={3880} t={`${manos.length} MANOS · ${pies.length} PIES · VISTAS (decide Fabian)`} />
        {manos.map((k, i) => (
          <g key={k}>
            <g transform={`translate(${90 + i * 150} 4030) scale(0.55 -0.55)`}>
              <Guante tipo={MANOS[k].guante} lado="D" angulo={90} />
            </g>
            <Rotulo x={110 + i * 150} y={4130} t={k} size={22} />
          </g>
        ))}
        {pies.map((k, i) => {
          const cx = 1330 + (i % 3) * 180;
          const cy = Math.floor(i / 3) === 0 ? 4000 : 4190;
          return (
            <g key={k}>
              <line x1={cx - 80} x2={cx + 80} y1={cy + 40} y2={cy + 40} stroke={INK} strokeWidth={2} strokeDasharray="6 6" />
              <g transform={`translate(${cx - 50} ${cy + 15}) scale(0.55 -0.55)`}><Pie lado="D" swap={PIES[k]} /></g>
              <Rotulo x={cx} y={cy + 105} t={k} size={20} />
            </g>
          );
        })}
        {vistas.map(([t, g], i) => (
          <g key={t}>
            <Cabeza cara={EXPRESIONES.sonrisa} x={1830 + i * 140} y={4080} alto={140} uid={`w${i}`} gira={g} />
            <Rotulo x={1830 + i * 140} y={4180 + (i % 2) * 26} t={t} size={17} />
          </g>
        ))}
      </svg>
    </AbsoluteFill>
  );
};
