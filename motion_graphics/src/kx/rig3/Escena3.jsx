// Prototipo Fase A del rig v3 y tira de caminar. 1080×1920 a sangre.
import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame } from "remotion";
import { DEBT, INK, PAPER, TYPE, tone } from "../tokens.js";
import { DISPLAY_FAMILY } from "../fonts";
import CUES from "../rig2/frase_cues.json";
import P3 from "./poses3.json";
import { parpadeo } from "../rig2/clips.js";
import { dos } from "../rig2/mates.js";
import { Tadeo3, geometria } from "./Tadeo3.jsx";
import { CAM3, ESC3, ESCB, caminar3, distanciaCam, estadoB, estadoProto } from "./logica3.js";
import { CLIPS3, clip3, duracionClip } from "./clips3.js";

const P = P3.poses;
const SUELO = tone(0.14);
const SOMBRA = tone(0.42);

const Set = ({ ancho = 1080, alto = 1920, horizonte = 1540 }) => (
  <svg width={ancho} height={alto} style={{ position: "absolute", inset: 0 }}>
    <rect width={ancho} height={alto} fill={PAPER} />
    <rect y={horizonte} width={ancho} height={alto - horizonte} fill={SUELO} />
    <path d={`M -10 ${horizonte} Q ${ancho / 2} ${horizonte - 8} ${ancho + 10} ${horizonte + 2}`} stroke={INK} strokeWidth={7} fill="none" />
    {[70, 160, 280].map((d, i) => <path key={d} d={`M ${-20 + i * 40} ${horizonte + d} L ${ancho + 20 - i * 30} ${horizonte + d + 4}`} stroke={tone(0.24)} strokeWidth={3} />)}
  </svg>
);

// Smear: si la mano viaja más de UMBRAL u/frame, 2 guantes fantasma sobre su arco.
const UMBRAL = 22;
const fantasmasDe = (frame) => {
  if (frame < 2) return [];
  const a = geometria(estadoProto(P, CUES.acentos, frame - 2).pose);
  const b = geometria(estadoProto(P, CUES.acentos, frame).pose);
  const out = [];
  for (const l of ["I", "D"]) {
    const p0 = a.brazos[l].W;
    const p1 = b.brazos[l].W;
    const v = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 2;
    if (v < UMBRAL) continue;
    const ang = (Math.atan2(p1[1] - p0[1], p1[0] - p0[0]) * 180) / Math.PI;
    [[0.35, 0.22], [0.7, 0.4]].forEach(([t, op]) => out.push({
      lado: l, x: p0[0] + (p1[0] - p0[0]) * t, y: p0[1] + (p1[1] - p0[1]) * t, ang, guante: a.brazos[l].guante, op,
    }));
  }
  return out;
};

export const KxRig3Proto = ({ soloTadeo = false }) => {
  const frame = useCurrentFrame();
  const st = estadoProto(P, CUES.acentos, frame);
  const c = ESC3.camara;
  const blink = frame >= 30 && frame < 60 ? 0 : parpadeo(frame, 3, ESC3.duracion);
  const salto = Math.max(0, st.pose.raiz.y);
  const w = st.alto * 0.42 * (1 - Math.min(0.5, salto / 500));
  const fant = soloTadeo ? [] : fantasmasDe(dos(frame));
  return (
    <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${st.camara})`, transformOrigin: `${c.cx}px ${c.cy}px` }}>
        {soloTadeo ? null : <Set horizonte={1650} />}
        <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          {soloTadeo ? null : <ellipse cx={st.x} cy={st.y + 6} rx={w / 2} ry={w * 0.07} fill={SOMBRA} />}
          <Tadeo3 pose={st.pose} x={st.x} y={st.y} alto={st.alto} uid="p3" frame={frame} semilla={11} parpadeo={blink}
            fantasmas={fant} silueta={soloTadeo} />
        </svg>
        {st.numero > 0 && !soloTadeo ? (
          <div style={{
            position: "absolute", ...ESC3.numeroCaja, display: "flex", alignItems: "center",
            justifyContent: "center", fontFamily: DISPLAY_FAMILY, fontWeight: TYPE.heroWeight, fontSize: TYPE.heroSize,
            color: DEBT, lineHeight: 1, transform: `scale(${st.numero})`, textShadow: `0 0 3px ${DEBT}`,
          }}>{ESC3.numero}</div>
        ) : null}
      </AbsoluteFill>
      {soloTadeo ? null : <Sequence from={ESC3.voz}><Audio src={staticFile("rig2_frase.wav")} /></Sequence>}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------ caminar de perfil
export const PERFIL_BASE = { ...P.neutro, id: "perfil", cola: { deltas: [-6, 4, 6, 4] } };
const ALTO_C = 1050;
export const KxRig3Caminar = ({ soloTadeo = false }) => {
  const frame = useCurrentFrame();
  const s = ALTO_C / 1000;
  const d = distanciaCam(frame, s);
  const { pose } = caminar3(PERFIL_BASE, d, distanciaCam(Math.max(0, frame - 4), s));
  const x = CAM3.entrada + d * s;
  return (
    <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
      {soloTadeo ? null : <Set />}
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        {soloTadeo ? null : <ellipse cx={x - 87 * s} cy={1766} rx={ALTO_C * 0.18} ry={ALTO_C * 0.03} fill={SOMBRA} />}
        <Tadeo3 pose={pose} x={x} y={1760} alto={ALTO_C} uid="c3" frame={frame} semilla={4} perfil silueta={soloTadeo}
          parpadeo={parpadeo(frame, 9, CAM3.duracion)} />
      </svg>
    </AbsoluteFill>
  );
};

// Tira: 8 dibujos de un ciclo (zancada completa), lado a lado.
export const KxRig3Tira = () => {
  const s = 0.62;
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <svg width={2400} height={900}>
        <line x1={0} x2={2400} y1={820} y2={820} stroke={INK} strokeWidth={3} />
        {Array.from({ length: 8 }, (_, k) => {
          const { pose } = caminar3(PERFIL_BASE, (k * 300) / 8, (k * 300) / 8 - 40);
          return <Tadeo3 key={k} pose={pose} x={250 + k * 290} y={820} alto={1000 * s} uid={`t${k}`} perfil boil={false} />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------ Fase B: biblioteca en hoja
// Cada pose de poses3.json: dibujo arriba, silueta negra sólida abajo.
export const BIBLIO = { cols: 5, celdaW: 480, celdaH: 980, alto: 330 };
export const KxRig3Biblioteca = () => {
  const ids = Object.keys(P);
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <svg width={BIBLIO.cols * BIBLIO.celdaW} height={Math.ceil(ids.length / BIBLIO.cols) * BIBLIO.celdaH}>
        {ids.map((id, i) => {
          const cx = (i % BIBLIO.cols) * BIBLIO.celdaW + BIBLIO.celdaW / 2;
          const y0 = Math.floor(i / BIBLIO.cols) * BIBLIO.celdaH;
          return (
            <g key={id}>
              <Tadeo3 pose={P[id]} x={cx} y={y0 + 420} alto={BIBLIO.alto} uid={`b${i}`} boil={false} />
              <Tadeo3 pose={P[id]} x={cx} y={y0 + 905} alto={BIBLIO.alto} uid={`bs${i}`} boil={false} silueta />
              <text x={cx} y={y0 + 955} textAnchor="middle" fontFamily={DISPLAY_FAMILY} fontWeight={800} fontSize={30} fill={INK}>
                {id + (P[id].especial ? " ★" : "")}
              </text>
            </g>
          );
        })}
      </svg>
    </AbsoluteFill>
  );
};

// Demostración del bucle correctivo: la misma pose con y sin el swap re-skineado.
export const KxRig3Swap = ({ usarSwap = false }) => {
  const frame = useCurrentFrame();
  const pose = { ...P.desplome, swaps: usarSwap ? ["torso_retrazado"] : [] };
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <svg width={1080} height={1920}>
        <Tadeo3 pose={pose} x={540} y={1700} alto={1130} uid="sw" frame={frame} boil={false} />
      </svg>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------ Fase B: escena completa
const fantasmasB = (frame) => {
  if (frame < 2) return [];
  const sa = estadoB(P, CUES.acentos, frame - 2);
  const sb = estadoB(P, CUES.acentos, frame);
  if (sa.pose.vista !== "frente" || sb.pose.vista !== "frente") return [];
  const a = geometria(sa.pose);
  const b = geometria(sb.pose);
  const out = [];
  for (const l of ["I", "D"]) {
    const p0 = a.brazos[l].W;
    const p1 = b.brazos[l].W;
    if (Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 2 < UMBRAL) continue;
    const ang = (Math.atan2(p1[1] - p0[1], p1[0] - p0[0]) * 180) / Math.PI;
    [[0.35, 0.22], [0.7, 0.4]].forEach(([t, op]) => out.push({ lado: l, x: p0[0] + (p1[0] - p0[0]) * t, y: p0[1] + (p1[1] - p0[1]) * t, ang, guante: a.brazos[l].guante, op }));
  }
  return out;
};
export const KxRig3EscenaB = ({ soloTadeo = false }) => {
  const frame = useCurrentFrame();
  const st = estadoB(P, CUES.acentos, frame);
  const c = ESCB.camara;
  const perfil = st.pose.vista === "perfil";
  const blink = frame >= 56 && frame < 90 ? 0 : parpadeo(frame, 3, ESCB.duracion);
  const salto = Math.max(0, st.pose.raiz.y);
  const w = st.alto * 0.42 * (1 - Math.min(0.5, salto / 500));
  const cx = st.x + (perfil ? ESCB.centroPerfil * (st.alto / 1000) : 0);
  return (
    <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${st.camara})`, transformOrigin: `${c.cx}px ${c.cy}px` }}>
        {soloTadeo ? null : <Set horizonte={1650} />}
        <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          {soloTadeo ? null : <ellipse cx={cx} cy={st.y + 6} rx={(perfil ? 0.7 : 1) * w / 2} ry={w * 0.07} fill={SOMBRA} />}
          <Tadeo3 pose={st.pose} x={st.x} y={st.y} alto={st.alto} uid="eb" frame={frame} semilla={11} parpadeo={blink}
            perfil={perfil} fantasmas={soloTadeo || perfil ? [] : fantasmasB(dos(frame))} silueta={soloTadeo} />
        </svg>
        {st.numero > 0 && !soloTadeo ? (
          <div style={{
            position: "absolute", ...ESC3.numeroCaja, display: "flex", alignItems: "center",
            justifyContent: "center", fontFamily: DISPLAY_FAMILY, fontWeight: TYPE.heroWeight, fontSize: TYPE.heroSize,
            color: DEBT, lineHeight: 1, transform: `scale(${st.numero})`, textShadow: `0 0 3px ${DEBT}`,
          }}>{ESC3.numero}</div>
        ) : null}
      </AbsoluteFill>
      {soloTadeo ? null : <Sequence from={ESCB.voz}><Audio src={staticFile("rig2_frase.wav")} /></Sequence>}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------ Fase B: los 8 clips seguidos
export const SECUENCIA_CLIPS = CLIPS3.map((n) => ({ n, dur: duracionClip(P, n) }));
export const DURACION_CLIPS = SECUENCIA_CLIPS.reduce((a, c) => a + c.dur, 0);
export const KxRig3Clips = () => {
  const frame = useCurrentFrame();
  let t = frame;
  let actual = SECUENCIA_CLIPS[0];
  for (const c of SECUENCIA_CLIPS) {
    actual = c;
    if (t < c.dur) break;
    t -= c.dur;
  }
  const { pose, perfil, d } = clip3(P, actual.n, t, 5);
  const alto = 1000;
  const s = alto / 1000;
  const x = perfil ? 540 - ESCB.centroPerfil * s : 540;
  const salto = Math.max(0, pose.raiz.y);
  const w = alto * 0.42 * (1 - Math.min(0.5, salto / 500));
  const desfase = -((d * s) % 160);
  return (
    <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
      <Set horizonte={1650} />
      <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        {/* marcas del suelo: se mueven al revés que el paso → el pie apoyado no patina */}
        {Array.from({ length: 9 }, (_, i) => <line key={i} x1={desfase + i * 160} x2={desfase + i * 160 - 40} y1={1840} y2={1900} stroke={tone(0.3)} strokeWidth={6} />)}
        <ellipse cx={perfil ? 540 : x} cy={1846} rx={(perfil ? 0.7 : 1) * w / 2} ry={w * 0.07} fill={SOMBRA} />
        <Tadeo3 pose={pose} x={x} y={1840} alto={alto} uid="cl" frame={frame} semilla={7} perfil={perfil}
          parpadeo={parpadeo(frame, 5, DURACION_CLIPS)} />
        <text x={540} y={330} textAnchor="middle" fontFamily={DISPLAY_FAMILY} fontWeight={900} fontSize={72} fill={INK}>{actual.n.toUpperCase()}</text>
      </svg>
    </AbsoluteFill>
  );
};
