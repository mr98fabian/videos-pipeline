// Escena de prueba del rig v2 (misión A) y hoja de vistas. 1080×1920 a sangre.
import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame } from "remotion";
import { DEBT, INK, PAPER, TYPE, tone } from "../tokens.js";
import { DISPLAY_FAMILY } from "../fonts";
import { TadeoV2 } from "./Cuerpo.jsx";
import { POSES } from "./pose.js";
import CUES from "./frase_cues.json";
import { ESCENA, estadoEscena, posesEscena } from "./escenaPrueba.js";
import { andar } from "./clips.js";

const SUELO = tone(0.14);
const SOMBRA = tone(0.42);

// Fondo de borde a borde: pared de papel y suelo con su línea de horizonte entintada.
const Set = () => (
  <svg width={ESCENA.ancho} height={ESCENA.alto} style={{ position: "absolute", inset: 0 }}>
    <rect width={ESCENA.ancho} height={ESCENA.alto} fill={PAPER} />
    <rect y={1540} width={ESCENA.ancho} height={ESCENA.alto - 1540} fill={SUELO} />
    <path d={`M -10 1540 Q 540 1532 1090 1542`} stroke={INK} strokeWidth={7} fill="none" />
    {[1610, 1700, 1820].map((y, i) => <path key={y} d={`M ${-20 + i * 40} ${y} L ${1100 - i * 30} ${y + 4}`} stroke={tone(0.24)} strokeWidth={3} />)}
  </svg>
);

// Tadeo con sombra de contacto (en el suelo) y de cel (silueta recortada por un semiplano).
const TadeoEnEscena = ({ st, frame, uid }) => {
  const salto = st.pose.root.y || 0;
  const w = st.alto * 0.42 * (1 - Math.min(0.5, salto / 600));
  return (
    <g>
      <ellipse cx={st.x} cy={st.y + 6} rx={w / 2} ry={w * 0.07} fill={SOMBRA} />
      <TadeoV2 pose={st.pose} x={st.x} y={st.y} alto={st.alto} uid={uid} frame={frame} semilla={11} parpadeo={st.parpadeo} />
      <clipPath id={`${uid}-cel`}><path d={`M ${st.x + 60} -100 L 1300 -100 L 1300 2100 L ${st.x + 260} 2100 Z`} /></clipPath>
      <g clipPath={`url(#${uid}-cel)`} opacity={0.2}>
        <TadeoV2 pose={st.pose} x={st.x} y={st.y} alto={st.alto} uid={`${uid}c`} frame={frame} semilla={11} parpadeo={st.parpadeo} silueta />
      </g>
    </g>
  );
};

// soloTadeo: solo la silueta de Tadeo, con la misma cámara (medir su alto en pantalla).
export const KxRig2Escena = ({ soloTadeo = false }) => {
  const frame = useCurrentFrame();
  const st = estadoEscena(POSES, CUES.cues, frame);
  const c = ESCENA.camara;
  if (soloTadeo) {
    return (
      <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
        <AbsoluteFill style={{ transform: `scale(${st.camara})`, transformOrigin: `${c.cx}px ${c.cy}px` }}>
          <svg width={ESCENA.ancho} height={ESCENA.alto} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
            <TadeoV2 pose={st.pose} x={st.x} y={st.y} alto={st.alto} uid="sol" frame={frame} semilla={11} silueta />
          </svg>
        </AbsoluteFill>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${st.camara})`, transformOrigin: `${c.cx}px ${c.cy}px` }}>
        <Set />
        <svg width={ESCENA.ancho} height={ESCENA.alto} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          <TadeoEnEscena st={st} frame={frame} uid="esc" />
        </svg>
        {st.numero > 0 ? (
          <div style={{
            position: "absolute", left: 20, top: 262, width: 470, height: 300, display: "flex", alignItems: "center",
            justifyContent: "center", fontFamily: DISPLAY_FAMILY, fontWeight: TYPE.heroWeight, fontSize: TYPE.heroSize,
            color: DEBT, lineHeight: 1, transform: `scale(${st.numero})`, textShadow: `0 0 3px ${DEBT}`,
          }}>{ESCENA.numero}</div>
        ) : null}
      </AbsoluteFill>
      <Sequence from={ESCENA.frase}><Audio src={staticFile("rig2_frase.wav")} /></Sequence>
    </AbsoluteFill>
  );
};

// Hoja de vistas: frente · 3/4 · perfil · perfil espejo, y 8 dibujos del caminar.
export const KxRig2Vistas = () => {
  const { perfil, tres } = posesEscena(POSES);
  const fila = [POSES.neutro, tres, perfil, { ...perfil, head: { ...perfil.head, view: "perfil_izq" } }];
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <svg width={2400} height={1500}>
        {fila.map((p, i) => <TadeoV2 key={i} pose={p} x={300 + i * 600} y={680} alto={560} uid={`v${i}`} boil={false} />)}
        {fila.map((p, i) => <TadeoV2 key={`s${i}`} pose={p} x={300 + i * 600} y={680} alto={560} uid={`vs${i}`} boil={false} silueta />).slice(0, 0)}
        {Array.from({ length: 8 }, (_, k) => {
          const d = (k * 300) / 8;
          const a = andar(perfil, d, "caminar");
          return <TadeoV2 key={`w${k}`} pose={a.pose} x={150 + k * 290} y={1440} alto={600} uid={`w${k}`} boil={false} />;
        })}
        <line x1={0} x2={2400} y1={1440} y2={1440} stroke={INK} strokeWidth={3} />
      </svg>
    </AbsoluteFill>
  );
};
