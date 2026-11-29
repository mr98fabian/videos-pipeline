# MISIÓN 0001 — Fase 4: Plantillas y montaje

Estado: en-auditoria · Rama: `feat/sistema-videos-korex-fase4` (sale de `origin/master` `812b225`) ·
Autor: Mijo · Diseño y construcción: Opus · Crítica: Opus en sesión separada

## Objetivo
Reconstruir las 6 plantillas del sistema KoreX (hook, tadeo, pizarra, héroe, giro,
cierre-bucle) y el overlay de CTA en el lenguaje nuevo —B/N estricto + rojo DEBT—, con
las 2 transiciones oficiales, y montarlas en una sola composición sobre el guion
del sobregiro. Además: el sprite del marcador de la pizarra (hallazgo #2 de la
crítica de la Fase 3) y la decisión sobre el prototipo `KorexMotion.jsx`.

## Criterios de aceptación ejecutables
1. Composición de prueba `KxVideo` con `scripts/korex-sobregiro-cortesia.json` y la
   voz real `qw_korex`: aparecen las 6 plantillas y el CTA (lo lista `gate.json → plantillas`).
2. Gate de la Fase 1 (`kx_gate.py`) en verde sobre el MP4: paleta, rojo ≤8 %, zona
   segura 0, sin color en la caja de Tadeo + 24 px (`char_boxes` de `tadeoBox()`).
3. Bucle: el último frame del cierre es el frame 0 del hook (diferencia medida fuera
   de la franja del karaoke).
4. Test del rebote: para cada sitio donde una plantilla pone a Tadeo, la caja de la
   pose con las manos ×1,25 (ACENTO) y ×1,12 de beat cabe en la zona segura.
5. Sprite del marcador en la cabeza del trazo, viaje por el aire con `liftMs` ≥ 80 ms
   sin escalar; el motor sigue determinista y `tests/test_kx_pizarra.py` en verde.
6. `py scripts/verify.py --ci --base origin/master` verde; PR con CI verde.
7. Crítica Opus aparte: «¿se lee como el sistema KoreX o como el prototipo viejo?».

No tocar: ni Flow ni Wan; el rig de Tadeo solo se usa (`<Tadeo cuerpo="lamina">`,
`tadeoBox()`), no se modifica.

---

## Parte A — Diseño (escrito antes de construir)

### A1. El escenario
Todo pasa sobre **PAPER**; la zona segura (840×960) es el escenario. Nada oscuro sale
de ella: el gate de la Fase 1 cuenta como fallo cualquier píxel oscuro fuera de la
caja, así que **el negativo del giro y el barrido de tinta se recortan a la zona
segura** (una tarjeta INK del tamaño exacto de la caja, no el frame entero).
Karaoke global (una instancia, Fase 1) en su franja y 1008-1248; grano y boil encima.

### A2. Las 6 plantillas + CTA
| Plantilla | Qué se ve | Movimiento | Rojo DEBT |
|---|---|---|---|
| **hook** | `hook_card` entero desde el frame 0 (DISPLAY 900, INK) arriba + Tadeo con la pose de la escena 0 | frame 0 se mueve: empuje de cámara ×1,34 → ×1 en 0,5 s | no |
| **tadeo** | Tadeo con su lámina (`cuerpo="lamina"`, solo las 5 aprobadas) a cuerpo entero; la pose del `character_term`, beat `*` con ACENTO ×1,12 | rig (idle + transición de pose); entra con `POP` | no |
| **pizarra** | el motor de la Fase 3 (`<Pizarra>`), **un solo tablero para todo el vídeo**: los elementos se resuelven contra `words.json` completo y cada escena de pizarra muestra el estado del tablero en su instante (mapa continuo, nada se borra) + sprite del marcador | trazo a ritmo de voz | solo la X del gesto «mito → X → verdad» |
| **héroe** | la cifra (`motion.hero.text`) en DISPLAY 260/900, con `label_top` encima y `label` debajo; Tadeo `asombro` pequeño abajo reacciona | count-up 0 → cifra en 0,6 s (`SUAVE`), golpe de escala al llegar (`ACENTO`) | la cifra |
| **giro** | negativo: tarjeta INK del tamaño de la zona segura, `twist_phrase` en PAPER, DISPLAY 900 | golpe: escala 1,08 → 1 con `ACENTO` + sacudida de 6 frames que decae | no |
| **cierre** | Tadeo vuelve a la pose del hook y el `hook_card` se reescribe | en los últimos 0,5 s repite al revés el empuje del hook (×1 → ×1,34), así **el último frame es el frame 0** | no |
| **CTA** (overlay) | chip INK con «SIGUE A TADEO» en PAPER, arriba de la zona segura; **nunca hablado** (PROMPT_MAESTRO: el «suscríbete» hablado marca el final) | entra/sale con `SUAVE` | no |

El CTA vive entre el 70 % y el 90 % del vídeo: fuera del hook y fuera del cierre, que
tiene que coincidir con el frame 0.

### A3. Transiciones: las 2 oficiales
La biblia (misión 0001, «solo dos transiciones oficiales») no las nombra;
BRANDING_KOREX.md §6 lista tres. Se toman **dos de esas tres**, sin inventar una:
- **Barrido de tinta** (sonido `paper`): una banda INK cruza la zona segura de
  izquierda a derecha en 10 frames y tapa el corte en su centro. Entre escenas de
  Tadeo y pizarra.
- **Flash-cut de papel** (sonido `impact`): 2 frames de PAPER liso y el corte, con
  la escena entrante a ×1,06 que asienta. Entra en el héroe y en el giro (los golpes).
- **Iris** (sonido `whoosh`): **no se construye** → conflicto **C4** sigue abierto
  (Fabian decide si son 2 o 3). Del hook nada (frame 0 sin transición) y al cierre
  nada (el bucle no debe tener costura).
Cortes duros siempre: ninguna dura más de 10 frames.

### A4. Rojo fuera de Tadeo + 24 px
`motion_graphics/src/kx/plantillas/layout.js` (JS puro, sin React) fija **dónde pone
cada plantilla a Tadeo** (`SITIOS`: x, y, escala) y **dónde puede haber rojo**
(`ROJO`: rectángulos de la cifra del héroe y del tablero). `cajaTadeo(sitio, pose)` =
`tadeoBox()` + 24 px. `comprobarRojo()` lanza error si un rectángulo rojo toca una caja
de Tadeo en la misma escena; lo llaman la composición (falla el render) y el test.
Los archivos de `tadeo/` siguen sin importar DEBT (test de la Fase 2).

### A5. Rebote
`tests/test_kx_plantillas.py` exporta `SITIOS` con node y, para cada sitio × pose
admitida, calcula la caja envolvente de la pose con las manos extendidas ×1,25 desde
el hombro (+ radio del guante) y la escala ×1,12 del beat: tiene que caber en la zona
segura. Igual que el test de la Fase 2, pero en los sitios de las plantillas, no solo
en la posición por defecto.

### A6. Sprite del marcador
En `trazo.mjs`: `markerAt(board, ms)` → `{x, y, down, ang}` o `null`.
- Dibujando: la punta en la cabeza del contorno (el último punto dibujado).
- Entre trazos: **`liftMs = 80` sin escalar** — la escala de la mano acelera los
  trazos, no el aire. Viaje del fin de un trazo al inicio del siguiente con
  suavizado, el marcador levantado (sombra corta separada de la punta).
- Entre elementos: el marcador se queda levantado donde terminó y viaja al
  siguiente elemento en los últimos ≤ 300 ms antes de su palabra (en el aire no
  se dibuja nada, así que no rompe «nada se dibuja antes de ser nombrado»). Si el
  hueco pasa de 1,5 s, se retira (desaparece) y reaparece.
- El presupuesto de la mano descuenta los levantamientos fijos antes de calcular la
  escala, así que ningún elemento pisa al siguiente.
- Dibujo: un rotulador INK/PAPER (cuerpo con contorno INK, punta INK) inclinado
  hacia abajo a la derecha (mano derecha), así nunca sale por arriba de la zona segura.
- Determinista: función pura del tiempo; `huella.mjs` añade `marker_hash`.
Cambia la huella de la Fase 3 (el horario de los trazos internos cambia con el
levantamiento de 80 ms): se regenera su evidencia y se explica en el Reporte.

### A7. Montaje
`kx_montaje.py` (driver, patrón de `kx_pizarra.py`): guion + `words.json` → manifest →
`npx remotion render KxVideo` → gate. Reutiliza de `korex_motion.py` el corte por
oración (`split_sentences`, `sentence_starts`). Escenas: 0 = hook, última = cierre,
la del `hero` = héroe, la del beat `*` / `twist_phrase` = giro, las de pizarra las fija
`motion.pizarra` del guion (si falta, las escenas sin `tadeo/<pose aprobada>`), el
resto tadeo. Una pose de Tadeo sin lámina aprobada cae a la aprobada más cercana
declarada en una tabla, nunca a PNG ni al prototipo.
Audio en esta fase: solo la voz (la cadena de sonido es la Fase 5).

### A8. LEGACY: `KorexMotion.jsx`
**Queda como referencia, no se borra.** Hoy `pipeline.py --voice qw_korex` va por
`korex_motion.py` → KorexMotion y es la única ruta que mezcla música y SFX; borrarla
rompe la producción antes de que exista la Fase 5. La ruta nueva es `kx_montaje.py`
→ `KxVideo`; el cambio de `pipeline.py` a la ruta nueva se hace cuando la Fase 5 tenga
el sonido (anotado en su misión). El encabezado de `KorexMotion.jsx` y
`korex_motion.py` lo declara LEGACY y apunta a la ruta nueva.

### A9. Pendientes que NO resuelve esta fase (los decide Fabian)
C4 (2 o 3 transiciones), C5 (largo del guion / 58 s), tono del trazador y velocidad
de la mano de la pizarra (#1 de la crítica de la Fase 3, es de guion).

---

## Reporte de ejecución (Opus) · 29 nov 2026

**Qué se hizo**
- `motion_graphics/src/kx/plantillas/Plantillas.jsx`: Hook, EscenaTadeo, EscenaPizarra, Heroe,
  Giro, Cierre, CtaOverlay y las 2 transiciones (`BarridoTinta`, `FlashPapel`).
- `motion_graphics/src/kx/plantillas/layout.js`: `SITIOS`, `ROJO`, `cajaTadeo()` (tadeoBox + 24),
  `comprobarRojo()`, `cajaRebote()`, `poseAprobada()` (tabla declarada de poses sin lámina).
- `motion_graphics/src/kx/KxVideo.jsx` (composición `KxVideo`) + `kx_montaje.py` (driver y gate).
- `trazo.mjs`: `markerAt()` + sprite `<Marcador>` en `KxPizarra.jsx`; `liftMs` 45 → 80 sin
  escalar; un trazo que arranca donde acabó el anterior (B, D) no levanta (`joinPx` 4);
  dos letras nuevas para el tablero 2 (G, I, N, T).
- LEGACY: `KorexMotion.jsx` y `korex_motion.py` **quedan como referencia** (encabezado
  LEGACY). `pipeline.py --voice qw_korex` sigue por ahí y funciona igual; el cambio a
  `kx_montaje.py` se hace cuando la Fase 5 tenga el sonido (A8).

**Auto-verificación, un artefacto por criterio** (`misiones/evidencia/0001-fase4/`)
| # | Criterio | Artefacto | ✅/❌ |
|---|---|---|---|
| 1 | 6 plantillas + CTA sobre el sobregiro con la voz real | `gate.json → plantillas`: hook [0], tadeo [1,6,7,9,10,11], pizarra [2,4,8], heroe [3], giro [5], cierre [12]; `cta` 1231-1582 f. `plantillas.png` (un still por plantilla) + `contactsheet.png`. MP4 de 58,6 s en `output/2026-11-29-kx-montaje/video.mp4`, render 143 s | ✅ |
| 2 | gate Fase 1 | `gate.json`: MP4 `off_palette_max 0,036 %`, `debt_max 2,9 %`, `safe_zone 0,0`, `char_color_fraction 0,0` sobre 52,6 M px de cajas de Tadeo + 24 px **por escena**; still del héroe `off 0,046 %`, `debt 2,8 %`; `fails: []` | ✅ |
| 3 | bucle | `gate.json → bucle`: |Δ| medio 0,82 (máx 2,0) entre el frame 0 y el último, fuera de la franja del karaoke (el resto es el grano, que cambia por frame). Por construcción el último frame es el hook congelado en su frame 0 | ✅ |
| 4 | rebote ×1,25 | `tests/test_kx_plantillas.py::test_rebote_acento_cabe_en_la_zona_segura`: 16 sitio×pose, todas dentro (`layout.json → rebote`) | ✅ |
| 5 | marcador | `tests/test_kx_pizarra.py`: determinista (`marker_hash` igual en dos procesos y al de `huella.json`), aire = 80 ms en los 48 levantamientos, la punta a < 12 px del trazo en los 126 frames apoyado; los 6 tests de la Fase 3 siguen verdes | ✅ |
| 6 | verify + CI | `py scripts/verify.py --ci --base origin/master` → `VERDE · tests: 151 passed, 1 xfailed`; CI en la PR | ✅ |
| 7 | crítica | sección *Crítica* | ✅ |

**El hash de la Fase 3 cambió (explicado):** `1fb5c81f…` → `c527298d…`. Con el aire fijo de 80 ms
cambia cuándo se dibuja cada trazo interno; la geometría y el primer trazo de cada elemento no
(sincronía 9/9 a ≤ 21 ms, gate verde). Evidencia de la Fase 3 regenerada con `py kx_pizarra.py`.

**Qué falló y se arregló (lo cazó el gate, no el ojo)**
- El hook a 96 px salía en 3 líneas y rebasaba la zona segura por arriba (0,19 % oscuro fuera):
  72 px y caja de 232 px.
- El CTA (texto PAPER de 44 px sobre INK) salía con antialias de subpíxel: franjas cian/naranja,
  0,12 % fuera de paleta y 0,14 % de color en la caja de Tadeo. Arreglo: capa no opaca
  (`opacity 0,999`) → antialias en grises.
- La cifra roja dejaba un halo verde del 4:2:0 del H.264 (0,062 % > 0,05 %): borde suavizado 3 px
  en DEBT → 0,036 %.

**Límites / pendientes**
- **`liftMs` 80 sin escalar choca con el guion actual:** 4 elementos del tablero 1 (`mito`,
  `tache`, `cargo`, `veces`) no caben en su hueco y la mano va a >×3 (`huella.json →
  mano_rapida`; `mito` pide 2 995 ms y tiene 940). Es el pendiente #1 (velocidad de la mano, de
  guion): el guion reescrito de la Fase 8 tiene que dar ese aire. El motor ya lo mide.
- En el piloto, `arrastre`, `cargo`, `subraya` y `total` se dibujan mientras está el héroe en
  pantalla (escena 3): cuando vuelve la pizarra ya están hechos. Se arregla con el guion de la Fase 8.
- La bruja del guion no existe en el sistema nuevo: sus escenas van a pizarra o al giro
  (`PLAN_SOBREGIRO`). El plan fijo existe porque el guion se escribió para el prototipo.
- Sin sonido (Fase 5): el MP4 solo lleva la voz.
- C4, C5, tono del trazador y velocidad de la mano siguen abiertos (A9).

## Crítica (Opus, sesión separada, no escribió el código)

**Veredicto: se lee como el SISTEMA KoreX.** En píxeles no queda nada del prototipo (ni
blueprint, ni barras/toggle/check, ni whip, ni parallax, ni Tadeo PNG). Rojo solo en la cifra y
en el tachado; pizarra trazo a trazo con el rotulador; karaoke invertido; CTA solo en pantalla.

| # | Sev. | Hallazgo (píxeles) | Qué se hizo |
|---|---|---|---|
| 1 | alta | El barrido no parecía tinta: rectángulo negro plano, borde recto, lineal | **Aplicado:** borde de tinta irregular (fijo, sin azar) y ease-in-out. **Sigue recortado a la zona segura** (propone frame completo): el gate de la Fase 1 no admite oscuro fuera de la caja; abrirlo es decisión de Mijo/Fabian |
| 2 | alta | f500: el karaoke de 3 líneas pisa «×3 COMPRAS» y el marcador | **Pendiente:** el tablero 1 llega a y ≈ 985 y la franja empieza en 1008; con 3 líneas de karaoke se tocan. Arreglo en el guion de la Fase 8 (tablero más corto) o reservar franja en `EscenaPizarra` |
| 3 | media | Mitad inferior vacía; Tadeo pequeño (~15 % del alto) | **Pendiente, chocaría con la zona segura:** todo vive en 840×960 (y 288-1248) por regla; Tadeo ya va al máximo que deja el test del rebote. Agrandarlo pide bajar los pies a la franja del karaoke |
| 4 | media | El giro: tarjeta negra estática ~7,5 s | **Pendiente:** es la oración más larga del guion; partirla o meter el texto por golpes va con el guion de la Fase 8 (regla «nada estático > 5 s») |
| 5 | baja | Karaoke de 4 palabras en 3 líneas | Pendiente (Fase 1: tope de 2 líneas) |
| 6 | baja | Bucle: el último frame no lleva el karaoke del frame 0 | Declarado: el karaoke se excluye de la medida del bucle; repetir la primera página al final pisaría la última palabra hablada |
