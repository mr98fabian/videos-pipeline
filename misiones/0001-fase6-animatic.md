# MISIÓN 0001 — Fase 6: modo animatic

Estado: en-curso · Rama: `feat/sistema-videos-korex-fase6` (apilada sobre `feat/sistema-videos-korex-fase5`, PR #20) ·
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

Criterio: **las dos Δ ≤ 120 ms en todas las palabras**. Whisper se corre igual como dato
auxiliar (cobertura de palabras y su Δ), sin decidir.

### A5. Qué no hace esta fase
No decide C4 (2 o 3 transiciones), C5 (largo del guion / 58 s), el tono del trazador ni la
velocidad de la mano: el animatic es justo la herramienta para que Fabian los juzgue.
