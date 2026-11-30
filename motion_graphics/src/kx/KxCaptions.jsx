// Karaoke KoreX con el patrón del template-tiktok de Remotion:
// Caption[] → createTikTokStyleCaptions → páginas → token activo resaltado.
// Encima de la agrupación por tiempo se fuerzan dos reglas de la biblia:
// 2-4 palabras por página y ninguna página cruza un fin de oración.
// Contraste (corrección C2, 29 nov): la franja cae a veces sobre una tarjeta INK
// (el Giro). `darkMs` = tramos [desdeMs, hastaMs) en que el fondo de la franja es
// INK; ahí el karaoke se invierte (texto PAPER, resaltado PAPER con texto INK).
// Además el texto lleva siempre un contorno del tono contrario: sobre papel no se
// ve (PAPER sobre PAPER) y en el borde de un barrido de tinta lo mantiene legible.
// `plateMs` = tramos de transición (barrido de tinta, flash): el fondo cambia de tono
// bajo la franja a mitad de cuadro, así que ahí la página va sobre una placa PAPER y
// todas sus palabras opacas; si no, las pendientes (0,32) se perdían sobre la tinta.
import React, { useMemo } from "react";
import { paginate } from "./paginate";
import { AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig } from "remotion";
import { INK, PAPER, SAFE, TYPE } from "./tokens";
import { DISPLAY_FAMILY } from "./fonts";

export const isDarkAt = (darkMs, ms) => (darkMs || []).some(([a, b]) => ms >= a && ms < b);

const Page = ({ page, darkMs, plateMs }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowMs = page.startMs + (frame / fps) * 1000;
  const plate = isDarkAt(plateMs, nowMs);
  const dark = !plate && isDarkAt(darkMs, nowMs);
  const fg = dark ? PAPER : INK;
  const bg = dark ? INK : PAPER;
  return (
    <div
      style={{
        fontFamily: DISPLAY_FAMILY,
        fontWeight: TYPE.captionWeight,
        fontSize: TYPE.captionSize,
        lineHeight: TYPE.captionLineHeight,
        textAlign: "center",
        textTransform: "uppercase",
        color: fg,
        width: SAFE.width,
        // las palabras nunca se parten; la página envuelve a 2 líneas entre palabras
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        columnGap: 8,
        rowGap: 4,
        ...(plate ? { background: PAPER, borderRadius: 18, padding: "6px 10px" } : {}),
      }}
    >
      {page.tokens.map((t, i) => {
        const active = nowMs >= t.fromMs && nowMs < t.toMs;
        const said = nowMs >= t.toMs;
        return (
          <span
            key={i}
            style={{
              whiteSpace: "nowrap",
              padding: "0 12px",
              borderRadius: 10,
              opacity: active || said || plate ? 1 : 0.32,
              background: active ? fg : "transparent",
              color: active ? bg : fg,
              WebkitTextStroke: `6px ${active ? fg : bg}`,
              paintOrder: "stroke fill",
            }}
          >
            {t.text}
          </span>
        );
      })}
    </div>
  );
};

// `bandTop`/`bandHeight` ubican la franja dentro de la zona segura; por
// defecto, el tercio inferior de la caja (y 1008-1248).
export const KxCaptions = ({ captions, darkMs = [], plateMs = [], bandTop = SAFE.bottom - 240, bandHeight = 240 }) => {
  const { fps } = useVideoConfig();
  const pages = useMemo(() => paginate(captions), [captions]);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {pages.map((page, i) => {
        const next = pages[i + 1];
        const from = Math.round((page.startMs / 1000) * fps);
        const until = next ? Math.round((next.startMs / 1000) * fps) : Math.round((page.endMs / 1000) * fps) + fps;
        if (until <= from) return null;
        return (
          <Sequence key={i} from={from} durationInFrames={until - from} layout="none">
            <div
              style={{
                position: "absolute",
                left: SAFE.left,
                width: SAFE.width,
                top: bandTop,
                height: bandHeight,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <Page page={page} darkMs={darkMs} plateMs={plateMs} />
            </div>
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
