# MISIÓN 0001 — Fase 6: modo animatic

Estado: en-auditoria · Rama: `feat/sistema-videos-korex-fase6` (apilada sobre `feat/sistema-videos-korex-fase5`, PR #20) ·
Autor: Mijo · Diseño y construcción: Opus

## Objetivo
Un modo de previsualización barato del montaje completo: el piloto entero (voz + karaoke +
pizarra + plantillas) en un MP4 que sale un orden de magnitud más rápido que el render final
y cuyo timing es **el mismo** que el del render final, para revisar ritmo y sincronía antes
de pagar el render caro.

## Criterios de aceptación ejecutables
1. `py kx_montaje.py --animatic` saca el animatic del piloto completo (59 s, voz + karaoke +
   pizarra + 6 plantillas + CTA) en `output/<fecha>-kx-animatic/animatic.mp4`.
2. Sincronía Δ ≤ 120 ms **por palabra** contra `words.json`, medida como se define en A4
   (`misiones/evidencia/0001-fase6/sync.json`).
3. Tiempo de render del animatic ≤ 1/10 del render completo, los dos medidos en esta máquina
   y de la misma forma (`tiempos.json`).
4. `py -m pytest -q tests` y `py scripts/verify.py --ci --base origin/master` verdes; PR con CI verde.

No tocar: ni Flow ni Wan; `motion_graphics/src/kx/tadeo/`; voz solo `qw_korex`.

---

## Parte A — Diseño (escrito antes de construir)

### A1. Qué lleva el animatic
- **La misma composición `KxVideo` y el mismo manifest**, generado por la misma
  `build_manifest()`. El manifest no sabe que es un animatic: el modo entra como una prop
  aparte (`animatic: true`), así el hash del manifest del animatic y el del render final
  coinciden y se puede comprobar (`sync.json → manifest_sha1`).
- Todo lo que decide el timing va dentro: escenas por oración, transiciones, karaoke (una
  instancia global), pizarra resuelta contra `words.json`, héroe, giro, CTA, cierre-bucle.
- **Voz `qw_korex` sola**, muxeada con FFmpeg. Sin música, sin SFX y sin el máster de dos
  pasadas: no mueven el timing y son la parte cara de la Fase 5.
- **Fuera, solo lo que cuesta y no mueve el timing**: el grano de película (un
  `feTurbulence` a pantalla completa, nuevo cada frame). El boil se queda salvo que la
  medición diga que pesa: es 1-2 px y no cambia ningún instante.

### A2. Resolución y fps
- **270×480 (`--scale=0.25`), 30 fps.** Se baja la resolución, no los fps: con los mismos
  fps el frame N del animatic es el mismo instante que el frame N del render final, y el
  karaoke se cuantiza igual (33 ms). A 15 fps la cuantización pasaría a 67 ms y la
  comparación frame a frame dejaría de ser directa.
- H.264 CRF 28, frames JPEG: es para mirar, no para publicar.
- **Enmienda tras medir (antes del Reporte):** a 30 fps el animatic no baja de 16-18 s
  contra 118 s del final (×6,5). El coste no es el contenido: **el mismo render con el
  manifest VACÍO tarda lo mismo (18 s)**, y 270×480 o 108×192 dan igual. Es el coste por
  frame de Remotion/Chrome en esta máquina (~57 ms por frame y pestaña, medido con
  `--concurrency=1`); ni `--concurrency` 8/16/24/32, ni `--gl=angle`, ni partir el render en
  2-4 procesos lo bajan (CPU llena). La única palanca es renderizar menos frames: se
  renderiza **1 de cada 2** (`--every-nth-frame=2`, MP4 a 15 fps, "en doses", lo normal en
  un animatic). La composición sigue a 30 fps y el manifest no cambia, así que el frame n
  del animatic es exactamente el frame 2n del final; el karaoke se ve como mucho 1 frame más
  tarde (33 ms). Con 1 de cada 3 el peor caso (33 ceil + 67 muestreo + 33 alineación)
  pasaría de 120 ms, por eso es 2 y no 3. La comparación de A4 tiene en cuenta el muestreo.

### A3. Tiempo máximo
≤ 1/10 del render completo de `KxVideo`, medido en la misma máquina, por el mismo comando
y con el reloj en el mismo sitio (llamada a `remotion render` + mux). Si el empaquetado
de webpack por sí solo se come el presupuesto, se empaqueta una vez y el bundle se reutiliza
mientras no cambie el código de `motion_graphics/src` (y entonces el render completo se mide
también con bundle reutilizado, para que la comparación sea justa).

### A4. Cómo se comprueba que el timing es el del render final
Whisper **no** sirve como medida con este umbral: su propio error de alineación por
palabra, medido en la Fase 1 sobre el mismo canal, es mediana 108 ms / p90 160 ms. Con un
umbral de 120 ms mediría a Whisper, no al animatic. Se mide con dos comprobaciones exactas:
1. **Audio (voz ↔ `words.json`).** Para cada palabra de `words.json`, el tramo `[start, end]`
   de `voice.wav` se busca por correlación cruzada en la pista del animatic dentro de
   ±250 ms. Δ = desfase hallado (resolución de una muestra a 16 kHz). Cubre mux, priming del
   AAC y cualquier recorte.
2. **Imagen (karaoke y cortes ↔ render final).** Para cada palabra, se alinea la franja del
   karaoke del animatic con la del render final (reducido a 270×480) en una ventana de ±4
   frames alrededor de su frame de entrada (`ceil(start·30)`), probando desplazamientos
   k ∈ [−6, 6]; Δ = k·33,3 ms. La ventana cruza el cambio de palabra activa, así que solo el
   k verdadero hace casar el antes y el después. Lo mismo con el frame entero en el inicio de
   cada escena (los cortes). El render final es correcto respecto a `words.json` por
   construcción (gate de la Fase 4).

Con el muestreo de la enmienda de A2, la Δ de imagen de cada palabra se suma en tres partes:
ceil del karaoke del final (≤ 33 ms) + retraso de muestreo del animatic (0 o 33 ms) + |k|·33 ms.
**Control negativo:** la misma medición sobre una copia del animatic con la voz retrasada
200 ms y la imagen adelantada 4 frames tiene que fallar; si pasara, la medición no vale.

Criterio: **las dos Δ ≤ 120 ms en todas las palabras**. Whisper se corre igual como dato
auxiliar (cobertura de palabras y su Δ), sin decidir.

### A5. Qué no hace esta fase
No decide C4 (2 o 3 transiciones), C5 (largo del guion / 58 s), el tono del trazador ni la
velocidad de la mano: el animatic es justo la herramienta para que Fabian los juzgue.

---

## Reporte de ejecución (Opus) · 29 nov 2026

**Qué se hizo**
- `kx_animatic.py` (nuevo): bundle de Remotion reutilizado por huella de `src/` (caché en
  `assets/cache/kx_bundle/`, ignorado), render del animatic (`--scale=0.25`, `--every-nth-frame=2`,
  CRF 28, JPEG, mudo), mux de la voz sola, y la medición: `sync_audio` (correlación cruzada
  por palabra), `sync_imagen` (alineación de frames contra el final, karaoke por palabra y
  cortes por escena), `control_negativo` (desfase inyectado que tiene que fallar) y
  `sync_whisper` (auxiliar, no decide).
- `kx_montaje.py --animatic [--con-final | --final MP4] [--whisper] [--control]`: mismo
  `build_manifest()`, misma `KxVideo`; el render normal escribe ahora `manifest.sha1` para
  poder compararse con un animatic.
- `KxVideo.jsx`: prop `animatic` APARTE del manifest; quita solo el grano y el `<Audio>`.
- `tests/test_kx_animatic.py` (10 tests, sin numpy/ffmpeg/node; los de evidencia leen
  `misiones/evidencia/0001-fase6/`).
- Enmienda a A2 (escrita antes de este Reporte, con la medición que la motiva): 1 de cada 2 frames.

**Auto-verificación, un artefacto por criterio** (`misiones/evidencia/0001-fase6/`; comando:
`py kx_montaje.py --animatic --con-final --whisper --control` → `OK`, rc 0)
| # | Criterio | Artefacto | ✅/❌ |
|---|---|---|---|
| 1 | animatic del piloto completo | `output/2026-11-29-kx-animatic/animatic.mp4`: 270×480, 15 fps, 879 frames, 58,6 s, voz AAC; `contactsheet.png` (karaoke, pizarra con el marcador, héroe $35, giro, CTA, Tadeo, barrido) | ✅ |
| 2 | Δ ≤ 120 ms por palabra | `sync.json`: **audio** 176/176 palabras, Δ máx **0,0 ms** (correlación mín. 0,989); **karaoke** 176/176, mediana 35 ms, p90 61,6 ms, máx **95,0 ms** (k: 150×0, 17×−1, 21×+1); **cortes** 12/12, máx 33,3 ms; `manifest_sha1` del animatic = el del final. **Control negativo** (voz +200 ms, imagen −4 frames): audio 176/176 fuera, karaoke 173/176 fuera, cortes 12/12 fuera → `detecta: true` | ✅ |
| 3 | render ≥ ×10 más rápido | `tiempos.json`: animatic **11,6 s** (render 10,6 + mux 1,0) contra final **129,7 s**, mismo bundle, misma función, misma máquina → **×11,18**. Bundle aparte: 3,8 s (8 s en frío), lo paga igual el final | ✅ (margen corto, ver abajo) |
| 4 | pytest + verify + CI | `py -m pytest -q tests` → 171 passed, 1 xfailed; `py scripts/verify.py --ci --base origin/master` → VERDE; CI: ver PR | ✅ |

**Cosas medidas que conviene saber**
- **El suelo del animatic no es el contenido, es Remotion en esta máquina.** Un manifest vacío
  tarda lo mismo que el piloto (18 s a 30 fps); 270×480 y 108×192 dan igual; ~57 ms por frame y
  pestaña con `--concurrency=1`. Concurrencia 8-32, `--gl=angle`/`swangle` o 2-4 procesos en
  paralelo no lo bajan (CPU llena). Por eso la única palanca fue renderizar la mitad de frames.
- **Margen del ×10 corto:** el final midió 118 s y 129,7 s en dos corridas; con 118 s la razón
  sería ×10,2. Con otra carga en la máquina puede quedarse justo debajo: el criterio se cumple
  hoy, pero no con holgura. Si hiciera falta más, la siguiente palanca no es de calidad: sería
  mantener un navegador abierto entre renders (API de `@remotion/renderer`), no bajar más fps.
- **Whisper confirma por qué no podía ser el criterio:** sobre el MISMO audio que la correlación
  mide con Δ = 0 ms, Whisper da mediana 68 ms, p90 108 ms, máx 208 ms y 9 palabras > 120 ms
  (cobertura 97,7 %). Mediría a Whisper, no al animatic.
- En el animatic el karaoke se ve hasta 1 frame (33 ms) más tarde que en el final por el
  muestreo; ya está dentro de la Δ medida.
- Observación (no es de esta fase): las dos pizarras abren con el tablero vacío durante el
  primer instante (7,4 s y 37,0 s en la hoja); pasa igual en el final.

**Pendientes que NO se resuelven aquí (los decide Fabian):** C4 (2 o 3 transiciones), C5 (largo
del guion / 58 s), tono del trazador y velocidad de la mano. El animatic sirve justo para juzgarlos.

**Rama / PR:** `feat/sistema-videos-korex-fase6`, apilada sobre `feat/sistema-videos-korex-fase5` (PR #20).
