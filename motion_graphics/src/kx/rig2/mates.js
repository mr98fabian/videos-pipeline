// Rig v2 — matemáticas puras del movimiento. Sin imports: lo usa node en los tests.
// Reglas: nada lineal sobre Tadeo (EASE no tiene «linear»), todo función pura del
// frame y de la semilla, y el personaje va en dos (on twos).

// El personaje dibuja un frame nuevo cada 2 (15 fps efectivos a 30 fps de render).
export const PASO = 2;
export const dos = (f) => f - (((f % PASO) + PASO) % PASO);

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mezcla = (a, b, p) => a + (b - a) * p;

export const EASE = {
  in: (t) => t * t * t,
  out: (t) => 1 - (1 - t) ** 3,
  inOut: (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2),
  inOutSine: (t) => -(Math.cos(Math.PI * t) - 1) / 2,
  // golpe con rebase: llega, se pasa y asienta con velocidad cero
  outBack: (t, s = 1.70158) => 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2,
};
export const facil = (nombre, t) => {
  const fn = EASE[nombre];
  if (!fn) throw new Error(`easing desconocido o prohibido: ${nombre}`);
  return fn(clamp(t));
};

// Respuesta de un muelle amortiguado a un escalón en t = 0 (frames). Cerrada, sin
// integrar: el mismo t da siempre el mismo valor. k = ω² por frame², d = ζ (< 1 rebota).
export const muelle = (t, { k, d }) => {
  if (t <= 0) return 0;
  const w = Math.sqrt(k);
  const wd = w * Math.sqrt(1 - d * d);
  return 1 - Math.exp(-d * w * t) * (Math.cos(wd * t) + ((d * w) / wd) * Math.sin(wd * t));
};

// Ruido determinista en [0, 1).
export const hash = (n, semilla = 0) => {
  const x = Math.sin(n * 127.1 + semilla * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

// Punto en un arco cuadrático de a a b: el control se aparta de la cuerda
// `curva` × su largo, hacia la izquierda de a→b (curva < 0, hacia la derecha).
export const arco = (a, b, p, curva = 0.25) => {
  const mx = (a[0] + b[0]) / 2;
  const my = (a[1] + b[1]) / 2;
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const c = [mx - dy * curva, my + dx * curva];
  const q = 1 - p;
  return [q * q * a[0] + 2 * q * p * c[0] + p * p * b[0], q * q * a[1] + 2 * q * p * c[1] + p * p * b[1]];
};
