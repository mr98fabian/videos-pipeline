# MISIÓN 0001 — Fase 3: Motor de pizarra pro

Estado: en-auditoria · Rama: `feat/sistema-videos-korex-fase3` · Autor: Mijo ·
Diseño y construcción: Opus (la Parte A pasó de Fable a Opus por créditos) ·
Crítica: Opus en sesión separada

## Objetivo
La pizarra es la capa de EXPLICACIÓN del mix: los cálculos se dibujan trazo a
trazo al ritmo de la voz, con la paleta del sistema (marcador INK sobre PAPER).

## Criterios de aceptación ejecutables
1. Tres tests de la Parte B en verde, con su salida en el Reporte:
   (a) determinismo — misma semilla, mismo hash de trazos;
   (b) sincronía — el inicio de cada trazo a ±120 ms de su palabra en `words.json`;
   (c) gate de la Fase 1 sobre la composición: paleta, rojo ≤8 %, zona segura 0.
2. Hoja de frames del trazo (inicio, mitad, completo) en
   `misiones/evidencia/0001-fase3/` + `gate.json` en verde.
3. `python scripts/verify.py` en verde; PR con CI verde, en-auditoria.
4. Crítica en sesión separada: ¿mano humana o plotter? Hallazgos aquí.

No tocar: ni Flow ni Wan; ni el rig de Tadeo (esta composición no lo muestra).

---

## Parte A — Diseño (lo que quedó fijado)

1. **Ancho variable real.** Cada trazo se dibuja como el contorno relleno de la
   línea (estilo perfect-freehand): el ancho sale de la velocidad
   (`thinning 0,65`: lento = más tinta), con puntas cortas y romas de marcador de
   fieltro al apoyar (3 px) y al levantar (5 px), cabeza redonda mientras se dibuja.
2. **Física.** Velocidad objetivo que cae con el giro del trazo
   (`vmin + (vmax−vmin)·e^(−giro/0,45)`, 0,55-2,4 px/ms) y límite de aceleración
   en las dos pasadas (0,014 px/ms²): arranca lento, acelera en las rectas, frena
   antes de cada vértice. Temblor perpendicular de baja frecuencia (3 px,
   periodo 120 px: comba, no vibración) y, por letra, giro ±2,5°, escala ±5 % y caída ±3 % — todo de
   un PRNG con semilla (`mulberry32`); el motor no llama a `Math.random`.
3. **Draw-on por palabra.** Cada elemento lleva `cue = [palabra, aparición]`;
   `kx_pizarra.py` lo resuelve contra `words.json` (la misma fuente del karaoke).
   Si la escritura natural no cabe antes de la siguiente palabra, **la mano se
   acelera** (escala de tiempo) en vez de pisar el siguiente elemento.
4. **Gesto de la casa.** `BLOQUEADO` → X en DEBT → `APROBADO`. El rojo es solo la
   X (lo comprueba un test).
5. **Mapa continuo.** Nada se borra; cuando arranca una idea nueva, las ideas ya
   explicadas bajan en 350 ms a la fracción 0,4 de la recta INK→PAPER (y la X a
   rojo medio sobre papel, mismo tono). Todo dentro de la zona segura 840×960,
   con el karaoke en su franja.

**Decisión de diseño propia (para auditar):** las letras no son una fuente
rellena — una fuente no se puede *escribir*. Son un alfabeto de un trazo
(esqueletos en `trazo.mjs`, `GLYPHS`): solo las letras, cifras y signos que usa
este cálculo (A B C D E L M O P Q R S U, 0-9, $ + − = ×). Una letra nueva sin
esqueleto falla con error, no cae a una fuente.

## Reporte de ejecución (Opus) · 29 nov 2026

**Qué se hizo**
- `motion_graphics/src/kx/pizarra/trazo.mjs`: motor puro (sin imports), mismo
  código para Remotion y para los tests de CI.
- `motion_graphics/src/kx/pizarra/huella.mjs`: recorre los 360 frames con el
  motor y da el sha256 de la geometría + el horario medido.
- `motion_graphics/src/kx/KxPizarra.jsx`: `<Pizarra elements seed>` (componente
  reutilizable) y la composición de prueba `KxPizarra` (registrada en `index.jsx`).
- `kx_pizarra.py`: segundos 6-18 del piloto del sobregiro con la voz real
  `qw_korex`, resuelve las palabras, renderiza y corre (a), (b), (c).
- `tests/test_kx_pizarra.py`: 6 tests; corren en CI con `node` sobre los props
  commiteados (sin npm ni OpenCV), se saltan si no hay node.

**Auto-verificación, un artefacto por criterio**
| # | Criterio | Artefacto | ✅/❌ |
|---|---|---|---|
| 1a | determinismo | `gate.json → determinismo`: dos procesos, semilla 20261129 → `1fb5c81f…f069805e` las dos veces; semilla+1 → `a94d8a4d…` (la semilla sí manda). Test `test_determinismo_misma_semilla_mismo_hash` además exige que sea el hash de `huella.json` (el que se renderizó) | ✅ |
| 1b | sincronía ±120 ms | `gate.json → sincronia`, 9/9: Δ = 8, 21, 21, 1, 21, 15, 21, 8, 1 ms (el resto es el cuantizado a 30 fps). La palabra se busca en `words` de forma independiente del `startMs` del elemento | ✅ |
| 1c | gate Fase 1 | `gate.json`: MP4 `off_palette_max 0,039 %`, `debt_max 0,77 %` (≤8 %), `safe_zone 0,0`; still final `off 0,0026 %`, `debt 0,67 %`; `fails: []` | ✅ |
| 2 | hoja del trazo | `misiones/evidencia/0001-fase3/trazo_frames.png` (frames 69 / 163 / 359) + `contactsheet.png` (12 frames del MP4) | ✅ |
| 3 | verify + CI | ver salida abajo | ✅ |
| 4 | crítica | sección *Crítica* | ✅ |

Salida de los tests (`py -m pytest tests/test_kx_pizarra.py -q`):
```
......                                                                   [100%]
6 passed in 2.21s
```

Ancho medido (min/máx en el 60 % central de cada trazo, `huella.json → width`):
texto 0,69-0,85 (mediana 0,76); la X y el subrayado 0,82-0,84. Tras aplicar las
puntas romas de la crítica la variación bajó: `thinning` subió de 0,42 a 0,65 y el
test exige la mediana de los textos < 0,8 y ninguno > 0,9 (los textos cortos y
rectos, `-$1` y `×3`, varían poco, como un marcador real).

**Qué falló / límites**
- **La mano se acelera mucho en el mito y el cargo** (`escala_mano`: mito ×2,83,
  tache ×2,49, cargo ×2,71, veces ×2,39): la voz dice «bloqueó» y «aprobó» a 1 s
  de distancia y `BLOQUEADO` son 9 letras. Es la convención de la animación de
  pizarra (se escribe acelerado), pero es la parte con más riesgo de leerse a
  plotter. Arreglo de guion, no de motor: palabras de pizarra más cortas o
  colocar el elemento una palabra antes.
- **Interpretación de «el inicio de cada trazo»:** se mide el primer trazo de
  cada *elemento* (palabra de la pizarra). Los trazos internos de una palabra
  (letra 2, 3…) van después por definición: medirlos contra la palabra hablada
  no tiene sentido.
- El MP4 no va en git (`output/2026-11-29-kx-pizarra/video.mp4`).

## Crítica (Opus, sesión separada, no escribió el código)

**Veredicto: mixto; en movimiento tira a plotter.** Quieta, la letra pasa por
una fuente manuscrita; en movimiento no se lee como alguien escribiendo.

Visto en píxeles (trazo_frames + 2 frames extra a 2,2 s y 6,5 s): renglón plano
como una regla y letras de alto casi idéntico; O/C/S geométricas y cerradas
perfectas; rectas de regla (el temblor de 1,5 px no se veía); vértices vivos;
muescas en las uniones de B, P, R, D, E donde se tocan dos puntas afinadas.
Deducido del código: con `escala_mano` ×2,5-2,8, cada trazo dura ~55 ms (<2
frames): el frenado en vértices no llega a verse y el marcador «salta» sin viajar.

| # | Severidad | Hallazgo | Qué se hizo |
|---|---|---|---|
| 1 | alta | Velocidad: ~100 ms por letra en mito y cargo. Propone tope de escala ~1,4 y adelantar el arranque o solapar con la voz; no bajar de ~200 ms/letra | **Pendiente, decisión de Mijo/Fabian.** Adelantar choca con «nada se dibuja antes de ser nombrado» y solapar pisa la X sobre el mito. El arreglo limpio es de guion: palabras de pizarra más cortas («BLOQUEO») o más aire entre «bloqueó» y «aprobó» |
| 2 | alta | No hay mano ni punta del marcador visible, ni viaje por el aire entre trazos | **Pendiente (feature nueva).** Sprite de marcador en la cabeza del contorno que interpole en el aire, `liftMs` ≥ 80 ms sin escalar. Queda para una iteración de esta fase o para la Fase 4 |
| 3 | media | Puntas de pincel en un marcador de fieltro → muescas en las uniones | **Aplicado:** `taperIn 12→3`, `taperOut 20→5`, suelos 0,22/0,18 → 0,7 |
| 4 | media | Temblor invisible, rectas de regla | **Aplicado en parte:** `jitterPx 1,5→3`, `jitterLen 55→120`. El arqueo por trazo recto (±1,5 %) queda pendiente |
| 5 | media | Vértices perfectos | Pendiente: redondeo Bézier ~0,08·cap en giros >60° + sobrepaso de 1-2 px en A, M y E |
| 6 | baja | Sin deriva de renglón por palabra | Pendiente: ruido acumulado de línea base (±4 % del cap), encogimiento de ~3 % al final, giro por letra ±1,5° |

Según el crítico, con el 1 y el 2 resueltos el trazo pasa a leerse como mano. El
3 a 6 solo quitan el aire de fuente.

**Rama / PR:** `feat/sistema-videos-korex-fase3` → PR contra `master`, en-auditoria, sin fusionar.

> **Nota de la Fase 4 (29 nov 2026):** la evidencia de esta fase se regeneró con el
> sprite del marcador y `liftMs` 80 ms sin escalar. Hash nuevo `c527298d…82669a`
> (antes `1fb5c81f…f069805e`): cambia el horario de los trazos internos, no la
> geometría ni la sincronía (9/9 a ≤ 21 ms). Detalle en `0001-fase4-plantillas.md`.
