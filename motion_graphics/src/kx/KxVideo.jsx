// KxVideo — el montaje de KoreX (Misión 0001, Fase 4). Recibe el manifest de
// kx_montaje.py: escenas por oración con su plantilla, los tableros de la
// pizarra resueltos contra words.json, el karaoke (una sola instancia global)
// y la voz. Cortes con las 2 transiciones oficiales. El último frame es el
// frame 0 del hook congelado: el bucle no tiene costura.
// Audio: el render sale mudo y la mezcla la pone kx_sonido (Fase 5).
// `animatic` (Fase 6) es una prop APARTE del manifest, para que el manifest del
// animatic y el del render final sean el mismo: quita solo lo que cuesta y no
// mueve ningún instante (el grano por frame y la pista de audio, que muxea FFmpeg).
import React from "react";
import { AbsoluteFill, Audio, Freeze, Sequence, staticFile } from "remotion";
import { PAPER } from "./tokens";
import { FilmGrain } from "./texture";
import { KxCaptions } from "./KxCaptions";
import {
  BARRIDO_FRAMES, BarridoTinta, Cierre, CtaOverlay, EscenaPizarra, EscenaTadeo, FLASH_FRAMES, FlashPapel, Giro, Heroe, Hook,
} from "./plantillas/Plantillas.jsx";

const Escena = ({ s, m, fps }) => {
  switch (s.kind) {
    case "hook": return <Hook text={m.hook.text} pose={s.pose} />;
    case "tadeo": return <EscenaTadeo pose={s.pose} desde={s.desde} beat={s.beat} uid={`t${s.i}`} />;
    case "pizarra": {
      const b = m.boards[s.board];
      return <EscenaPizarra elements={b.elements} seed={b.seed} offsetMs={(s.from / fps) * 1000} />;
    }
    case "heroe": return <Heroe text={s.hero.text} label={s.hero.label} labelTop={s.hero.label_top} />;
    case "giro": return <Giro text={s.text} dur={s.dur} />;
    case "cierre": return <Cierre text={m.hook.text} pose={s.pose} poseHook={m.hook.pose} dur={s.dur} />;
    default: throw new Error(`KxVideo: plantilla desconocida ${s.kind}`);
  }
};

// Escenas cuyo fondo bajo la franja del karaoke es INK (hoy, solo el Giro): el
// karaoke se invierte en ellas (C2). Sale del manifest, no de tiempos a mano.
export const DARK_KINDS = ["giro"];
export const darkRangesMs = (m) => m.scenes
  .filter((s) => DARK_KINDS.includes(s.kind))
  .map((s) => [(s.from / m.fps) * 1000, ((s.from + s.dur) / m.fps) * 1000]);

// Cuadros de transición (mismos tramos que las <Sequence> de abajo) con un margen de
// un cuadro a cada lado: el karaoke va sobre placa PAPER (C2, revisión cuadro a cuadro).
export const plateRangesMs = (m) => m.scenes.slice(1).filter((s) => s.trans).map((s) => {
  const [a, b] = s.trans === "flash" ? [s.from, s.from + FLASH_FRAMES] : [s.from - BARRIDO_FRAMES / 2, s.from + BARRIDO_FRAMES / 2];
  return [((a - 1) / m.fps) * 1000, ((b + 1) / m.fps) * 1000];
});

export const KxVideo = ({ manifest: m, animatic = false }) => {
  const fps = m.fps;
  const last = m.durationInFrames - 1;
  return (
    <AbsoluteFill style={{ background: PAPER }}>
      {m.voice && !animatic ? <Audio src={staticFile(m.voice)} /> : null}
      {m.scenes.map((s) => (
        <Sequence key={s.i} from={s.from} durationInFrames={s.kind === "cierre" ? s.dur - 1 : s.dur} layout="none">
          <Escena s={s} m={m} fps={fps} />
        </Sequence>
      ))}
      {m.scenes.slice(1).map((s) => (s.trans === "flash" ? (
        <Sequence key={`tr${s.i}`} from={s.from} durationInFrames={FLASH_FRAMES} layout="none"><FlashPapel /></Sequence>
      ) : s.trans === "barrido" ? (
        <Sequence key={`tr${s.i}`} from={s.from - BARRIDO_FRAMES / 2} durationInFrames={BARRIDO_FRAMES} layout="none"><BarridoTinta /></Sequence>
      ) : null))}
      {m.cta ? (
        <Sequence from={m.cta.from} durationInFrames={m.cta.dur} layout="none"><CtaOverlay text={m.cta.text} dur={m.cta.dur} /></Sequence>
      ) : null}
      <KxCaptions captions={m.captions} darkMs={darkRangesMs(m)} plateMs={plateRangesMs(m)} />
      {/* bucle: el último frame es el frame 0 del hook */}
      <Sequence from={last} durationInFrames={1} layout="none">
        <Freeze frame={0}><Hook text={m.hook.text} pose={m.hook.pose} /></Freeze>
      </Sequence>
      {animatic ? null : <FilmGrain />}
    </AbsoluteFill>
  );
};
