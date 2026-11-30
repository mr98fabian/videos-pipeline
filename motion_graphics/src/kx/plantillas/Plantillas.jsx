// Las 6 plantillas de KoreX + el overlay de CTA (Misión 0001, Fase 4).
// Lenguaje nuevo: PAPER como escenario, INK como línea, DEBT solo en la cifra
// del héroe y en la X de la pizarra. Ningún TEXTO sale de la zona segura; los
// fondos sí van a sangre (el giro es negativo de borde a borde, 29 nov 2026:
// la tarjeta del tamaño de la caja se leía como «una pantalla dentro de la pantalla»).
// Dónde va Tadeo y dónde puede haber rojo: layout.js (lo comprueban los tests).
import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { DEBT, HEIGHT, INK, PAPER, SAFE, SPRING, TYPE, WIDTH } from "../tokens";
import { DISPLAY_FAMILY } from "../fonts";
import { Tadeo } from "../tadeo/Tadeo.jsx";
import { Pizarra } from "../KxPizarra";
import { CTA, GIRO_TEXT, HERO, HOOK_TEXT, ROJO, SITIOS, comprobarRojo, poseAprobada } from "./layout.js";

const PUSH = 0.12; // empuje de cámara del frame 0 (= escala del beat: cabe por el test del rebote)
const PUSH_FRAMES = 15;

const Titulo = ({ text, color = INK, size = TYPE.titleSize, top, height, style }) => (
  <div style={{
    position: "absolute", left: SAFE.left, width: SAFE.width, top, height, display: "flex",
    alignItems: "center", justifyContent: "center", textAlign: "center", padding: "0 24px", boxSizing: "border-box",
    fontFamily: DISPLAY_FAMILY, fontWeight: TYPE.titleWeight, fontSize: size, lineHeight: 1.02, color,
    textTransform: "uppercase", letterSpacing: -1, overflow: "hidden", WebkitFontSmoothing: "antialiased", ...style,
  }}>{text}</div>
);

// Movimiento continuo del personaje ENTERO (no del rig): vaivén desde los pies,
// flote suave y asentamiento al entrar y en cada cambio de dibujo. Una pose = un
// dibujo hace que entre poses Tadeo quede quieto y el cambio se lea a saltos
// («como a 2 fps», Fabian 29 nov 2026); esto le da un movimiento fluido a 30 fps.
export const VIDA = { vaivenGrados: 0.8, vaivenPeriodo: 96, flotepx: 6, flotePeriodo: 54, asienta: 0.06, asientaFrames: 8 };
const asentar = (f) => (f < 0 || f > VIDA.asientaFrames ? 0 : VIDA.asienta * (1 - f / VIDA.asientaFrames) ** 2);
const TadeoEn = ({ sitio, pose, desde, t0 = 0, beat = false, escalaExtra = 1, uid }) => {
  const frame = useCurrentFrame();
  const s = SITIOS[sitio];
  const p = poseAprobada(pose);
  const d = desde ? poseAprobada(desde) : null;
  const rot = VIDA.vaivenGrados * Math.sin((2 * Math.PI * frame) / VIDA.vaivenPeriodo);
  const dy = -VIDA.flotepx * (0.5 - 0.5 * Math.cos((2 * Math.PI * frame) / VIDA.flotePeriodo));
  const sq = Math.max(asentar(frame), d && d !== p ? asentar(frame - t0 - 3) : 0); // 3 = CAMBIO_LAMINA
  return (
    <AbsoluteFill style={{ transformOrigin: `${s.x}px ${s.y}px`,
      transform: `translateY(${dy.toFixed(2)}px) rotate(${rot.toFixed(3)}deg) scale(${(1 + sq * 0.6).toFixed(4)}, ${(1 - sq).toFixed(4)})` }}>
      <Tadeo cuerpo="lamina" uid={uid} semilla={uid.length * 7}
        {...(d && d !== p ? { desde: d, hacia: p, t0 } : { pose: p })}
        x={s.x} y={s.y} escala={s.escala * escalaExtra} beat={beat} />
    </AbsoluteFill>
  );
};

// 1. HOOK — la promesa entera desde el frame 0 y movimiento desde el frame 0.
export const Hook = ({ text, pose }) => {
  const frame = useCurrentFrame();
  const k = interpolate(frame, [0, PUSH_FRAMES], [1 + PUSH, 1], { extrapolateRight: "clamp", easing: (u) => 1 - (1 - u) ** 3 });
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <TadeoEn sitio="hook" pose={pose} escalaExtra={k} uid="hook" />
      <Titulo text={text} size={HOOK_TEXT.size} top={HOOK_TEXT.top} height={HOOK_TEXT.height} />
    </AbsoluteFill>
  );
};

// 2. TADEO — la emoción: su lámina, su pose, el beat con ACENTO ×1,12.
export const EscenaTadeo = ({ pose, desde, beat, uid }) => (
  <AbsoluteFill style={{ background: PAPER }}>
    <TadeoEn sitio="tadeo" pose={pose} desde={desde} t0={0} beat={beat} uid={uid} />
  </AbsoluteFill>
);

// 3. PIZARRA — el motor de la Fase 3; un tablero continuo para todo el vídeo.
export const EscenaPizarra = ({ elements, seed, offsetMs }) => (
  <AbsoluteFill style={{ background: PAPER }}>
    <Pizarra elements={elements} seed={seed} offsetMs={offsetMs} />
  </AbsoluteFill>
);

// 4. HÉROE — la cifra que duele, sola y en DEBT: count-up y golpe al llegar.
const partirCifra = (txt) => {
  const m = String(txt).match(/^(\D*)(\d+(?:[.,]\d+)?)(.*)$/);
  return m ? { pre: m[1], n: Number(m[2].replace(",", ".")), post: m[3] } : { pre: "", n: null, post: txt };
};
export const Heroe = ({ text, label, labelTop }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  comprobarRojo(ROJO.heroe, [{ sitio: "heroe", pose: "asombro" }]);
  const COUNT = 18;
  const { pre, n, post } = partirCifra(text);
  const u = spring({ frame, fps, config: SPRING.SUAVE, durationInFrames: COUNT });
  const shown = n === null ? text : `${pre}${Math.round(n * Math.min(1, u))}${post}`;
  const golpe = frame < COUNT ? 1 : 1 + 0.15 * (1 - spring({ frame: frame - COUNT, fps, config: SPRING.ACENTO }));
  const r = ROJO.heroe[0];
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <Titulo text={labelTop} size={56} top={HERO.labelTop} height={64} style={{ fontWeight: 800 }} />
      <div style={{
        position: "absolute", left: r.x, top: r.y, width: r.w, height: r.h, display: "flex", alignItems: "center",
        justifyContent: "center", fontFamily: DISPLAY_FAMILY, fontWeight: TYPE.heroWeight, fontSize: TYPE.heroSize,
        color: DEBT, lineHeight: 1, transform: `scale(${golpe})`, fontVariantNumeric: "tabular-nums",
        // borde rojo suavizado 3 px: el 4:2:0 del H.264 dejaba un halo verde (fuera de paleta) en el canto duro
        textShadow: `0 0 3px ${DEBT}`,
      }}>{shown}</div>
      <Titulo text={label} size={64} top={HERO.label} height={80} />
      <TadeoEn sitio="heroe" pose="asombro" uid="heroe" />
    </AbsoluteFill>
  );
};

// 5. GIRO — negativo (tarjeta INK = zona segura) y golpe en el texto.
// Fase 8: después del golpe la tarjeta seguía quieta hasta el corte (7 s en el piloto; el gate
// Día 0 la paró: STYLE §6, nada estático más de 5 s). Ahora el texto sigue empujando despacio
// (×1 → ×1,10 en toda la escena) y cada 2 s da un pulso corto: lee como un golpe sostenido.
export const Giro = ({ text, dur = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const push = dur > 0 ? interpolate(frame, [0, dur], [0, 0.1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 0;
  const t = frame % (2 * fps);
  const pulso = frame >= 2 * fps ? 0.03 * Math.max(0, 1 - t / 8) : 0;
  const k = 1 + 0.25 * (1 - spring({ frame, fps, config: SPRING.ACENTO })) + push + pulso;
  const shake = frame < 6 ? Math.round(Math.sin(frame * 2.7) * 8 * (1 - frame / 6)) : 0;
  return (
    <AbsoluteFill style={{ background: INK }}>
      <Titulo text={text} color={PAPER} size={104} top={SAFE.top + GIRO_TEXT.pad} height={SAFE.height - 240 - 2 * GIRO_TEXT.pad}
        style={{ transform: `translateX(${shake}px) scale(${k})` }} />
    </AbsoluteFill>
  );
};

// 6. CIERRE — vuelve a la pose del hook y repite su empuje al revés: el último
// frame es el frame 0 (KxVideo congela el hook en ese frame).
export const Cierre = ({ text, pose, poseHook, dur }) => {
  const frame = useCurrentFrame();
  const t0 = Math.max(0, dur - PUSH_FRAMES - 12);
  const k = interpolate(frame, [dur - PUSH_FRAMES, dur - 1], [1, 1 + PUSH], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: (u) => u ** 3 });
  const textOn = frame >= dur - 8;
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      <TadeoEn sitio="cierre" pose={poseHook} desde={pose} t0={t0} escalaExtra={k} uid="cierre" />
      {textOn ? <Titulo text={text} size={HOOK_TEXT.size} top={HOOK_TEXT.top} height={HOOK_TEXT.height} /> : null}
    </AbsoluteFill>
  );
};

// CTA — overlay visual, nunca hablado. Chip INK arriba de la zona segura.
export const CtaOverlay = ({ text = "SIGUE A TADEO", dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const inn = spring({ frame, fps, config: SPRING.SUAVE, durationInFrames: 10 });
  const out = spring({ frame: frame - (dur - 10), fps, config: SPRING.SUAVE, durationInFrames: 10 });
  const y = Math.round((1 - inn + out) * -(CTA.height + 24));
  return (
    <div style={{ position: "absolute", left: SAFE.left, width: SAFE.width, top: CTA.top, height: CTA.height, overflow: "hidden" }}>
      {/* El texto PAPER pequeño sobre INK salía con antialias de subpíxel (franjas
          de color: 0,07 % fuera de paleta, lo cazó el gate). Una capa no opaca
          (opacity 0,999) obliga a Chrome a usar antialias en escala de grises. */}
      <div style={{ position: "absolute", left: (SAFE.width - 520) / 2, top: y, width: 520, height: CTA.height, background: INK, borderRadius: 38 }} />
      <div style={{
        position: "absolute", left: (SAFE.width - 520) / 2, top: y, width: 520, height: CTA.height, color: PAPER,
        display: "flex", alignItems: "center", justifyContent: "center",
        fontFamily: DISPLAY_FAMILY, fontWeight: 900, fontSize: 44, letterSpacing: 1, opacity: 0.999, willChange: "opacity",
      }}>{text}</div>
    </div>
  );
};

// TRANSICIONES OFICIALES (2 de las 3 de BRANDING_KOREX §6; el iris queda fuera, C4).
// Barrido de tinta: una banda INK cruza el cuadro entero en 10 frames (corte en el centro).
export const BARRIDO_FRAMES = 10;
// Borde de tinta irregular (fijo: semilla constante) y ease-in-out; a sangre
// (el gate salta estos cuadros: kx_gate.zonas_sangre).
const BORDE = Array.from({ length: 49 }, (_, k) => {
  const y = (k / 48) * HEIGHT;
  const dx = 40 * Math.sin(k * 0.55) + 18 * Math.sin(k * 1.9 + 1) + 6 * Math.sin(k * 4.1);
  return [dx, y];
});
export const BarridoTinta = () => {
  const frame = useCurrentFrame();
  const u = interpolate(frame, [0, BARRIDO_FRAMES], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const e = u < 0.5 ? 2 * u * u : 1 - (-2 * u + 2) ** 2 / 2;
  const W = WIDTH + 240;
  const lead = -120 + e * (WIDTH + 240) * 2; // borde delantero
  const tail = lead - W; // borde trasero
  const edge = (x0, dir) => BORDE.map(([dx, y]) => `${(x0 + dir * dx).toFixed(1)} ${y.toFixed(1)}`);
  const d = `M${edge(tail, -1).join(" L")} L${edge(lead, 1).reverse().join(" L")} Z`;
  return (
    <svg style={{ position: "absolute", left: 0, top: 0, overflow: "hidden" }} width={WIDTH} height={HEIGHT}>
      <path d={d} fill={INK} />
    </svg>
  );
};
// Flash-cut de papel: 2 frames de PAPER liso tapando el corte.
export const FLASH_FRAMES = 2;
export const FlashPapel = () => <AbsoluteFill style={{ background: PAPER }} />;
