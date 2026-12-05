// Fase C — CINE: la escena completa con mundo por capas (ComfyUI, B/N), cámara
// 2.5D (push-in, parallax, micro-sacudida), boil sembrado en todo el dibujo,
// grano de película, fantasmas de manos y pies en lo rápido. Rojo solo en «$35».
import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { DEBT, PAPER, TYPE, tone } from "../tokens.js";
import { DISPLAY_FAMILY } from "../fonts";
import { FilmGrain } from "../texture.jsx";
import CUES from "../rig2/frase_cues.json";
import P3 from "./poses3.json";
import { parpadeo } from "../rig2/clips.js";
import { dos } from "../rig2/mates.js";
import { BoilRig } from "../rig2/Cuerpo.jsx";
import { Tadeo3, geometria } from "./Tadeo3.jsx";
import { ESC3, ESCB, estadoB } from "./logica3.js";
import { CINE, camara, impactos } from "./camara3.js";

const P = P3.poses;
const IMPS = impactos(P, CUES.acentos);
const SOMBRA = tone(0.42);
const UMBRAL = { mano: 22, pie: 18 };

// Fantasmas (motion blur dibujado): manos y pies que viajan más que el umbral.
export const fantasmasCine = (frame) => {
  if (frame < 2) return [];
  const sa = estadoB(P, CUES.acentos, frame - 2);
  const sb = estadoB(P, CUES.acentos, frame);
  if (sa.pose.vista !== sb.pose.vista) return [];
  const perfil = sb.pose.vista === "perfil";
  const a = geometria(sa.pose, perfil);
  const b = geometria(sb.pose, perfil);
  // de perfil el cuerpo avanza: la velocidad cuenta en el mundo (x de Tadeo incluida)
  const dx = (sb.x - sa.x) / (sb.alto / 1000);
  const out = [];
  const add = (tipo, l, p0, p1, extra) => {
    const v = Math.hypot(p1[0] + dx - p0[0], p1[1] - p0[1]) / 2;
    if (v < UMBRAL[tipo]) return;
    const ang = (Math.atan2(p1[1] - p0[1], p1[0] - p0[0]) * 180) / Math.PI;
    // en el espacio del cuerpo de AHORA: el rastro queda detrás en el mundo
    [[0.35, 0.2], [0.7, 0.38]].forEach(([t, op]) => out.push({
      tipo, lado: l, x: p0[0] - dx + (p1[0] - (p0[0] - dx)) * t, y: p0[1] + (p1[1] - p0[1]) * t, ang, op, ...extra,
    }));
  };
  for (const l of ["I", "D"]) {
    add("mano", l, a.brazos[l].W, b.brazos[l].W, { guante: a.brazos[l].guante });
    if (perfil) add("pie", "D", a.piernas[l].W, b.piernas[l].W, { pie: "colgando" });
  }
  return out;
};

const Capa = ({ k, frame, children, z = 0 }) => {
  const c = camara(frame, k, IMPS);
  const [cx, cy] = CINE.centro;
  return (
    <AbsoluteFill style={{ zIndex: z, transform: `translate(${c.x}px, ${c.y}px) scale(${c.escala})`, transformOrigin: `${cx}px ${cy}px` }}>
      {children}
    </AbsoluteFill>
  );
};
// Capa raster con boil propio (en dos, sembrado) — el fondo también «hierve» como dibujo a mano.
// opacidad < 1 sobre el papel = perspectiva atmosférica: cuanto más lejos, más gris la línea.
const Raster = ({ src, frame, id, style, escala = 1.4, opacidad = 1 }) => (
  <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible", opacity: opacidad }}>
    <defs><BoilRig id={id} frame={frame} semilla={id.length} escala={escala} /></defs>
    <image href={staticFile(src)} filter={`url(#${id})`} {...style} preserveAspectRatio="none" />
  </svg>
);

export const KxRig3Cine = ({ soloTadeo = false }) => {
  const frame = useCurrentFrame();
  const st = estadoB(P, CUES.acentos, frame);
  const perfil = st.pose.vista === "perfil";
  const blink = frame >= 56 && frame < 90 ? 0 : parpadeo(frame, 3, ESCB.duracion);
  const salto = Math.max(0, st.pose.raiz.y);
  const w = st.alto * 0.42 * (1 - Math.min(0.5, salto / 500));
  const cx = st.x + (perfil ? ESCB.centroPerfil * (st.alto / 1000) : 0);
  if (soloTadeo) {
    // solo la silueta, con la MISMA cámara: mide la holgura con el número
    return (
      <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
        <Capa k={CINE.capas.tadeo} frame={frame}>
          <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
            <Tadeo3 pose={st.pose} x={st.x} y={st.y} alto={st.alto} uid="cs" frame={frame} semilla={11} perfil={perfil} silueta />
          </svg>
        </Capa>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{ background: PAPER, overflow: "hidden" }}>
      <Capa k={CINE.capas.fondo} frame={frame} z={0}>
        {/* fondo: la placa sin su franja de arriba (reloj repetido), a sangre */}
        <Raster src="rig3_fondo.png" frame={frame} id="bf" style={{ x: -130, y: -420, width: 1340, height: 2382 }} opacidad={0.42} />
        <AbsoluteFill style={{ background: tone(0.1), mixBlendMode: "multiply", opacity: 0.35 }} />
      </Capa>
      <Capa k={CINE.capas.medio} frame={frame} z={1}>
        <Raster src="rig3_medio.png" frame={frame} id="bm" style={{ x: -120, y: 1180, width: 700, height: 467 }} opacidad={0.72} />
      </Capa>
      <Capa k={CINE.capas.tadeo} frame={frame} z={2}>
        <svg width={1080} height={1920} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          <ellipse cx={cx} cy={st.y + 6} rx={(perfil ? 0.7 : 1) * w / 2} ry={w * 0.07} fill={SOMBRA} />
          <Tadeo3 pose={st.pose} x={st.x} y={st.y} alto={st.alto} uid="ci" frame={frame} semilla={11} parpadeo={blink}
            perfil={perfil} fantasmas={fantasmasCine(dos(frame))} />
        </svg>
      </Capa>
      <Capa k={CINE.capas.frente} frame={frame} z={3}>
        <Raster src="rig3_frente.png" frame={frame} id="bp" style={{ x: 800, y: 1180, width: 520, height: 780 }} />
      </Capa>
      {/* el número es pantalla, no mundo: no hace parallax y nunca toca a Tadeo */}
      {st.numero > 0 ? (
        <div style={{
          position: "absolute", zIndex: 4, ...ESC3.numeroCaja, display: "flex", alignItems: "center",
          justifyContent: "center", fontFamily: DISPLAY_FAMILY, fontWeight: TYPE.heroWeight, fontSize: TYPE.heroSize,
          color: DEBT, lineHeight: 1, transform: `scale(${st.numero})`, textShadow: `0 0 3px ${DEBT}`,
        }}>{ESC3.numero}</div>
      ) : null}
      <AbsoluteFill style={{ zIndex: 5 }}><FilmGrain /></AbsoluteFill>
    </AbsoluteFill>
  );
};
