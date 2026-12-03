# MISIÓN 0012 — Misión A: Biblia de Tadeo + Rig v2 + escena de prueba

Rama `feat/rig-tadeo-v2` (desde `master` `05a8b52`). Orden de Fabian del
2026-12-01 (Fases 0–1 de la hoja de ruta «nivel película»). Código puro, sin
Flow, sin Wan, sin IA de vídeo; voz solo `qw_korex`.

## Objetivo

Que Tadeo deje de parecer un títere: animación limitada pose a pose con
librería de poses especiales (escuela *The Cuphead Show!*), probada en una
escena de 5–7 s comparable con el piloto F8 v2.

## Contexto — qué se reutiliza (Fase 0, punto 1)

| Pieza actual | Dónde | Uso en el rig v2 |
|---|---|---|
| Cuerpo por piezas trazado de la hoja madre | `motion_graphics/src/kx/tadeo/partes.jsx` + `traza.js` | **Base del dibujo.** Ya está descompuesto: cabeza, orejas, mechón, torso, brazos/piernas como tubos con perfil trazado, cola de 24 tramos, guantes, pies. No hace falta redibujar para la vista frontal. |
| Mangueras Bézier de largo fijo (IK de curva) | `tadeo/poses.js` (`_manguera`, `brazoGeo`, `piernaGeo`) | El esqueleto de extremidades del v2: objetivo = mano o pie. Añadido: objetivo explícito del tobillo por pierna (`objI/objD`). |
| Squash con volumen (`sx·sy = 1`) | `tadeo/acting.js` (`squash`) | Igual. |
| 10 expresiones, 4 miradas, 5 guantes, bocas trazadas | `poses.js`, `partes.jsx` | Entran tal cual al catálogo; se suman 2 expresiones, 4 bocas, 3 manos y 6 swaps de pie. |
| Láminas trazadas por pose (`kx_lamina.py`, `tadeo/laminas/`) | 5 poses | No se usan en el v2: son un dibujo entero por pose (no se articula). Quedan como referencia de pose. |
| Boil y silueta | `texture.jsx` (`BoilDefs`), `Tadeo.jsx` | Se reutilizan en la Fase 1 (boil sembrado on-twos). |

Prueba de que el rig neutro no cambió: `py kx_parecido.py` re-medido tras los
añadidos — IoU 0,9898 y todas las marcas idénticas; solo cambia la `huella`
del archivo (`misiones/evidencia/0001-fase2/parecido.json`).

## Criterios de aceptación ejecutables

Fase 0 (esta entrega):
1. Catálogos como datos: `py -m pytest -q tests/test_rig2_biblia.py` — 12
   expresiones, 9 visemas, 8 manos, 6 pies, 10 poses; cada pose es un objeto
   `Pose` completo que solo referencia swaps que existen en el dibujo.
2. Siluetas legibles: el mismo test mide la hoja commiteada (> 30 % de negro
   sólido en cada celda de silueta).
3. Rojo nunca sobre Tadeo: el test busca `DEBT` en `partes.jsx`.
4. Rig v1 intacto: `py kx_parecido.py` (IoU ≥ 0,98, marcas ±3 %).
5. `py -m pytest -q tests` y `py scripts/verify.py --ci --base origin/master` en verde.

Fase 1 (tras la aprobación de Fabian): los de la orden — determinismo
frame-a-frame, pies sin patinaje medido, cero `interpolate` lineal sobre
Tadeo, Tadeo 60–80 % del alto en la reacción, escena a sangre 1080×1920.

## Trabajo — Fase 0

### La Biblia (congelada, pendiente del visto de Fabian)

Datos en `motion_graphics/src/kx/rig2/biblia.json` (clave `biblia`):

- **Proporciones** (medidas de la hoja madre): alto 1000 u; cabeza ≈ 42 % del
  alto (2,4 cabezas); hombro (±132, 603), cadera (±133, 222), tobillo (±112, 90);
  brazo 235 u, pierna 137 u; grosores 59 / 68 u. Cabeza grande, cuerpo pera,
  piernas cortas: nunca alargar piernas para «estilizar».
- **Silueta**: orejas redondas separadas, antifaz + hocico crema, cola anillada
  detrás de la cadera, guantes de 4 dedos mayores que la muñeca, y en toda pose
  de acción los brazos FUERA de la masa del torso.
- **Línea**: exterior 7,3 u · interior 5,0 u · fina 3,6 u.
- **Paleta**: INK `#111111`, PAPER `#F4F1EA` y la recta INK→PAPER en Tadeo;
  DEBT `#C8102E` solo en el número de deuda, nunca sobre Tadeo.
- **Extremidades**: mangueras Bézier de largo fijo con taper (perfil trazado),
  IK de curva hacia mano o pie; nunca codos ni rodillas en ángulo.
- **Animación**: render 30 fps, personaje on-twos (15 fps efectivos), todo
  determinista (boil, springs y parpadeo = función pura de frame + semilla), y
  cero interpolación lineal.

### Formato `Pose` (datos)

```json
{ "id": "sorpresa", "root": {"x": 0, "y": 14, "rot": 0}, "torsoSquash": 1.14, "torsoLean": -6,
  "head": {"view": "frente", "tilt": 4, "look": "camara", "dy": 24},
  "armL": {"target": [-330, 760], "bend": 0.5, "handSwap": "garra", "handRot": 20, "layer": "delante"},
  "armR": {"…": "…"},
  "legL": {"target": [-100, 90], "footSwap": "puntillas"}, "legR": {"…": "…"},
  "tail": {"rizo": 0.9, "alza": 30, "spring": {"k": 0.18, "d": 0.72, "lag": 3}},
  "ears": {"i": -18, "d": -18, "spring": {"k": 0.18, "d": 0.72, "lag": 2}},
  "expression": "susto", "mouth": "susto" }
```

Unidades del rig (u, y hacia arriba, origen entre los pies). L/R = lado de
**pantalla**. `rig2/pose.js` (`poseAEst`) traduce una Pose al dibujo, función pura.

### Catálogos (swaps)

- **12 expresiones**: las 10 del rig + `susto` y `abatido` (★ en la hoja).
- **9 bocas/visemas** con su letra de Rhubarb: reposo X · cerrada A · MBP A ·
  FV G · abierta D · O E · sonrisa B · susto — · esfuerzo C. Nuevas en el dibujo:
  `mbp`, `fv`, `abierta`, `susto`, `dientes`.
- **8 manos**: abierta, puño, señala, palma, agarra + **pulgar, garra, relajada**.
- **6 pies**: plantado, punta, puntillas, talón, colgando, aplastado (swap del pie
  trazado: giro sobre talón/punta/tobillo y aplastado).
- **10 poses**: neutro, anticipación, sorpresa, desplome, señalar, encogerse,
  pánico, celebrar, caminar_contacto, correr_pasada.

Hoja de contacto: `misiones/evidencia/rig2/hoja_biblia.png` (render
`npx remotion still src/index.jsx KxRig2Hoja`).

## PARADA — decisiones de Fabian antes de la Fase 1

**D1 · Vistas 3/4 y perfil (ambigüedad real de diseño).** Hoy solo existe la
vista frontal trazada. En la hoja (esquina inferior derecha) se ve la opción A.

- **A · Falso 3/4 por paralaje** (ya está en el rig, gratis): desplaza ojos,
  hocico y boca dentro del cráneo. Lee como «mira de lado» pero **no gira**; el
  perfil se rompe. Con A, Tadeo camina siempre de frente o en diagonal
  frontal, y «entra caminando» desde un lado se ve como un deslizamiento.
- **B · Cabezas y torso 3/4 + perfil dibujados como swaps nuevos**: láminas
  generadas con la API de Nano Banana que ya existe (misión 4, céntimos) y
  trazadas con `kx_lamina.py`, descompuestas en las mismas piezas. ~1 día más.
  Es la única forma de un caminar de perfil sin patinaje creíble.

Recomendación: **B** (la escena de prueba entra caminando: sin vista lateral el
anti-patrón «deslizarse sin ciclo» es casi inevitable).

**D2 · ¿Tadeo habla?** `STYLE.md` §1: «Tadeo no habla: hay un solo narrador en
off». La orden pide cerrar la escena con una frase en lip-sync. ¿Excepción
para esta prueba (el lip-sync queda como capacidad del rig) o la frase la dice
el narrador y Tadeo solo reacciona?

**Defecto visto en la hoja, para la Fase 1:** con squash fuerte (anticipación,
desplome) asoman costuras de pelaje en cuello y pecho, heredadas del rig v1.

## Reporte — Fase 0

- Catálogos y Biblia: `motion_graphics/src/kx/rig2/biblia.json`; adaptador
  `rig2/pose.js`; hoja `rig2/Hoja.jsx` (composición `KxRig2Hoja`).
- Añadidos en el dibujo (sin cambiar lo existente): `partes.jsx` (3 manos, 5
  bocas, swap de pie, `Pie` exportado), `poses.js` (objetivo de tobillo).
- Evidencia: `misiones/evidencia/rig2/hoja_biblia.png`.
- `py -m pytest -q tests` → 207 passed, 1 xfailed. `py kx_parecido.py` → OK
  (rig v1 idéntico).
- Estado: **PARADA de Fase 0**, esperando D1, D2 y el visto de la Biblia.
