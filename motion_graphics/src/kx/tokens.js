// Design tokens de KoreX — la única fuente de color, tipo, zona segura y texturas.
// Toda plantilla futura (Fases 2-4) importa de aquí; ningún componente escribe
// un hex o un tamaño de fuente propio. korex_qa.check_palette lee los mismos
// valores (PALETTE_RGB en korex_qa.py) — si cambias uno, cambia el otro.

export const FPS = 30;
export const WIDTH = 1080;
export const HEIGHT = 1920;

// Paleta cerrada. DEBT es el único color: solo pizarra y número héroe,
// nunca sobre un personaje, ≤8 % de los píxeles de cualquier frame.
export const INK = "#111111";
export const PAPER = "#F4F1EA";
export const DEBT = "#C8102E";
export const PALETTE = { INK, PAPER, DEBT };
export const DEBT_MAX_FRACTION = 0.08;

// Zona segura de Shorts: caja de 888×1264. Fuera quedan la UI de YouTube
// arriba (216), abajo (440: título, descripción, barra), y la columna de
// botones a la derecha (144). Todo texto y todo número vive dentro.
// (29 nov 2026: era 840×960 con 672 px abajo y el tercio inferior del vídeo
// salía vacío; Fabian: «no se ve en pantalla completo».)
export const SAFE = { left: 48, top: 216, width: 888, height: 1264 };
SAFE.right = SAFE.left + SAFE.width; // 936
SAFE.bottom = SAFE.top + SAFE.height; // 1480

// Tipografías: exactamente dos (las carga fonts.js).
//  DISPLAY → números, títulos y karaoke. MARKER → la pizarra.
export const DISPLAY = "Archivo";
export const MARKER = "Permanent Marker";

export const TYPE = {
  captionSize: 72, // spec: 64-80 px
  captionWeight: 800,
  captionLineHeight: 1.08,
  titleSize: 96,
  titleWeight: 900,
  heroSize: 260,
  heroWeight: 900,
  markerSize: 84,
};

// Karaoke (patrón template-tiktok de Remotion).
export const CAPTIONS = {
  combineTokensWithinMilliseconds: 800,
  minWords: 2,
  maxWords: 4,
};

// Grano de película: sutil, acromático, cambia cada frame.
export const GRAIN = { opacity: 0.07, baseFrequency: 0.85 };

// Boiling line: el contorno "hierve" como animación dibujada a mano.
// Cambia de dibujo cada `step` frames y cicla entre `variants` dibujos
// (en vez de un ruido nuevo por frame, que se ve digital).
export const BOIL = { step: 2, variants: 3, scale: 2.6, baseFrequency: 0.018 };

// Tonos de Tadeo (Misión 0001, Fase 2, A1): fracción de INK sobre PAPER.
// No son colores nuevos: son puntos de la recta INK→PAPER, que el gate
// cuenta como neutros. tone() los convierte en el rgb() que pinta el SVG.
// T_OSCURO (misión 0006, decisión de Fabian 27 nov 2026): gris de pies y anillos
// de cola de las láminas de pose (0,664-0,724, mediana 0,682); T_MASK no llega.
// Iteración 2 (I2-2 punto 5): 6 tonos medidos por zona en la vista frontal de
// la hoja madre (el T_FUR 0,46 de A1 era el tono de sombra de la madre).
// kx_trazo.TONOS repite estos valores (lo vigila tests/test_tadeo_parecido.py).
export const TADEO_TONE = { T_WHITE: 0, T_CREAM: 0.09, T_MEDIO: 0.25, T_FUR: 0.39, T_FUR_SOMBRA: 0.47, T_MASK: 0.64, T_OSCURO: 0.69, T_INK: 1 };

const _rgb = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
export const tone = (frac) => {
  const a = _rgb(PAPER);
  const b = _rgb(INK);
  const c = a.map((v, i) => Math.round(v + (b[i] - v) * frac));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
};

// Presets de spring de la casa (A7). POP lleva una masa por capa del rig.
export const SPRING = {
  POP: { damping: 12, stiffness: 200, mass: { ligera: 0.5, media: 0.6, pesada: 0.8 } },
  SUAVE: { damping: 200, stiffness: 100, mass: 1 },
  ACENTO: { damping: 8, stiffness: 200, mass: 0.6 },
};
