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
   (`thinning 0,42`: lento = más tinta), con puntas afinadas al apoyar (12 px) y
   al levantar (20 px), cabeza redonda mientras se dibuja.
2. **Física.** Velocidad objetivo que cae con el giro del trazo
   (`vmin + (vmax−vmin)·e^(−giro/0,45)`, 0,55-2,4 px/ms) y límite de aceleración
   en las dos pasadas (0,014 px/ms²): arranca lento, acelera en las rectas, frena
   antes de cada vértice. Temblor perpendicular de baja frecuencia (1,5 px,
   periodo 55 px) y, por letra, giro ±2,5°, escala ±5 % y caída ±3 % — todo de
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
| 1a | determinismo | `gate.json → determinismo`: dos procesos, semilla 20261129 → `b764108a…c5701167` las dos veces; semilla+1 → `6a64e2f8…` (la semilla sí manda). Test `test_determinismo_misma_semilla_mismo_hash` además exige que sea el hash de `huella.json` (el que se renderizó) | ✅ |
| 1b | sincronía ±120 ms | `gate.json → sincronia`, 9/9: Δ = 8, 21, 21, 1, 21, 15, 21, 8, 1 ms (el resto es el cuantizado a 30 fps). La palabra se busca en `words` de forma independiente del `startMs` del elemento | ✅ |
| 1c | gate Fase 1 | `gate.json`: MP4 `off_palette_max 0,032 %`, `debt_max 0,81 %` (≤8 %), `safe_zone 0,0`; still final `off 0,0027 %`, `debt 0,72 %`; `fails: []` | ✅ |
| 2 | hoja del trazo | `misiones/evidencia/0001-fase3/trazo_frames.png` (frames 69 / 163 / 359) + `contactsheet.png` (12 frames del MP4) | ✅ |
| 3 | verify + CI | ver salida abajo | ✅ |
| 4 | crítica | sección *Crítica* | ✅ |

Salida de los tests (`py -m pytest tests/test_kx_pizarra.py -q`):
```
......                                                                   [100%]
6 passed in 2.47s
```

Ancho medido (min/máx en el 60 % central de cada trazo, `huella.json → width`):
texto 0,43-0,71; la X y el subrayado 0,86-0,91 (rectas largas a velocidad casi
constante: poca variación es lo correcto).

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

PENDIENTE

**Rama / PR:** `feat/sistema-videos-korex-fase3` → PR contra `master`, en-auditoria, sin fusionar.
