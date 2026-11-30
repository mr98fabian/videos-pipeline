# STYLE — guía de estilo canónica de KOREX («Pizarra de Tadeo»)

**Léelo primero.** Cada misión lee este archivo antes que cualquier otro `.md` de
estilo. Es una síntesis: no inventa reglas, las reúne y dice de dónde sale cada
una. Si una regla no cabe aquí o aquí se contradice con el código, **manda el
código** (`motion_graphics/src/kx/tokens.js` para paleta, tipo y zona segura) y se
corrige este archivo, nunca al revés. Los datos propios medidos ganan a cualquier
benchmark externo (`INDEX.md`, «Conflictos conocidos»).

Alcance: canal **KOREX** (`@KoreXFS`, finanzas satíricas en español, protagonista
Tadeo). HiddenFacts e ImPixxel tienen sus propias reglas en `CLAUDE.md` y no se
rigen por esta guía.

Leyenda de fuentes: «— fuente: X» = archivo del repo. «— fuente: orden de Fabian,
cola del 29 nov 2026» = regla que viene de la orden y no está escrita en ningún
otro archivo todavía.

---

## 1. El mix «Pizarra de Tadeo»

Tres papeles, cada uno con su herramienta; no se mezclan:

- **Tadeo = emoción.** Reacciona, se equivoca, aprende. No habla: hay un solo
  narrador en off que le habla a él y al espectador. — fuente: BRANDING_KOREX.md §2
- **Pizarra = explicación.** Todo lo que hay que entender (el cálculo, la
  escalada, «mito → X → verdad») se dibuja en la pizarra, trazo a trazo y a ritmo
  de la voz. — fuente: misiones/0001-sistema-videos-korex.md (plan de fases, Fase 3)
- **Número héroe = impacto.** La cifra que duele, enorme, sola, en rojo DEBT. —
  fuente: misiones/0001-sistema-videos-korex.md (conflicto 1, «solo en la pizarra y
  el número héroe»)

La definición del mix en tres papeles — fuente: orden de Fabian, cola del 29 nov 2026.

Los inserts de infografía estilo Vox solo como corte puntual en el dato duro; si se
vuelven el lenguaje principal matan la identidad vintage. — fuente: BRANDING_KOREX.md §8

## 2. Formato

- **Vertical 1080×1920 a 30 fps.** — fuente: `motion_graphics/src/kx/tokens.js`
  (`WIDTH`, `HEIGHT`, `FPS`)
- **Mínimo 58 s por Short.** `youtube_api.upload_video` lo bloquea; nada bajo 15 s
  sale jamás.
  — fuente: misiones/INSTRUCCIONES.md (regla 4) y CLAUDE.md («Shorts 2026 metrics»)
- **Blanco y negro estricto**, con el único acento rojo DEBT (ver §3 y conflicto C1).
  El B/N se fuerza en el motor, no se le pide al modelo de imagen (devuelve color).
  — fuente: BRANDING_KOREX.md §3 y tokens.js
- **Tadeo: dibujo rubber hose de los años 30**, entintado a mano, trazo de pincel de
  grosor variable, guantes blancos de cuatro dedos. Prohibido por escrito: *flat
  vector*, *clean digital illustration*, *modern cartoon*. — fuente: BRANDING_KOREX.md §1
- **Zona segura 840×960**: `SAFE = { left: 48, top: 288, width: 840, height: 960 }`
  (x 48-888, y 288-1248). Todo texto, número y personaje vive dentro; fuera quedan
  la UI de YouTube y la columna de botones. — fuente: tokens.js
- **Sin cold-open, sin intro, sin logo antes de la voz.** La decisión de quedarse
  se toma antes del segundo 1. — fuente: CLAUDE.md («The opening 2 seconds»),
  GANCHO_SHORTS_2026.md
- **El guion cierra en bucle**: la última frase enlaza con la primera para que el
  reinicio no tenga costura. — fuente: BRANDING_KOREX.md §8, CLAUDE.md
- **Frase 2 = primer trozo de la promesa**, no la presentación de Tadeo; ni fechas
  ni ambientación histórica en los primeros 15 s. — fuente: RETENTION_CHECKLIST.md
  («KOREX — la frase 2»)
- Segunda persona, tono ácido y callejero, analogía cotidiana (el frasco de
  dulces), sin muertes ni funerales por defecto. — fuente: BRANDING_KOREX.md §8

## 3. Paleta

Cerrada a tres colores. Tokens: `INK`, `PAPER`, `DEBT`. — fuente: tokens.js

| Token | Hex | Uso |
|---|---|---|
| `INK` | `#111111` | línea, texto, fondo oscuro |
| `PAPER` | `#F4F1EA` | papel, pizarra, fondo claro |
| `DEBT` | `#C8102E` | **solo** pizarra y número héroe; **≤ 8 %** de los píxeles de cualquier frame (`DEBT_MAX_FRACTION = 0.08`); **nunca sobre Tadeo** |

- Los grises de Tadeo no son colores nuevos: son puntos de la recta INK→PAPER
  (`TADEO_TONE`, `tone()`), y el gate los cuenta como neutros. — fuente: tokens.js
- Ningún componente escribe un hex propio; todo sale de `tokens.js`. Si cambias un
  valor, cambia también `PALETTE_RGB` en `korex_qa.py`. — fuente: tokens.js
- Grano de película sutil y acromático (`GRAIN`) y *boiling line* (`BOIL`) sobre
  el contorno para que lea dibujado a mano, no digital. — fuente: tokens.js

## 4. Tipografías

Exactamente dos, ambas OFL, cargadas por `fonts.js`. — fuente: tokens.js,
misiones/0001-sistema-videos-korex.md (Fase 1)

- **Archivo 800/900** (`DISPLAY`): números, títulos y karaoke. Karaoke 72 px peso
  800; título 96 px peso 900; número héroe 260 px peso 900.
- **Permanent Marker** (`MARKER`): la pizarra, 84 px.

## 5. Voz

- **Sintética, `qw_korex`** (Qwen3-TTS VoiceDesign, local, gratis). Cadena exacta en
  `KOREX_VOICE` (`tools/qwen_tts/synth.py`); muestra congelada en
  `assets/voice_refs/korex_narrador.wav`. Una voz por canal, para siempre: cambiarla
  es cambiar de marca. — fuente: BRANDING_KOREX.md §7, VOZ_TTS_EMOCIONAL.md
- **Nunca la voz real de Fabian en contenido público.** — fuente: misiones/INSTRUCCIONES.md (regla 8)
- Carácter: grave, cálido, mordaz, nunca grita. Acento mexicano **forzado**
  (nombrar México y prohibir el ceceo; «español neutro» devuelve castellano). —
  fuente: BRANDING_KOREX.md §7
- La ñ y las tildes se escriben; `py lint_enie.py scripts/<guion>.json` antes de
  producir. — fuente: BRANDING_KOREX.md §7
- Emoción en dosis: máximo 2-3 puntos marcados por Short. — fuente: VOZ_TTS_EMOCIONAL.md

## 6. Ritmo y animación

- **Corte o cambio visual cada 2-3 s; nada estático más de 5 s.** — fuente:
  SOUND_DESIGN_RETENCION.md §2, EDICION_GUIONES.md §1.2
- **Holds de pose ≥ 10 frames (0,33-0,5 s)**; dos cambios de pose a menos de 10
  frames es error de la escena. **Tadeo nunca queda congelado** (idle de dos senos
  inconmensurables). Squash que conserva volumen (`sx·sy = 1`). Arranque mirada →
  cabeza → torso → brazos → cola; parpadeo 42/58. — fuente:
  misiones/0001-fase2-rig-tadeo.md (A6, criterio 4)
- **Springs de la casa** (`SPRING.POP`, `SUAVE`, `ACENTO`) en `tokens.js`; beat `*`
  (la escena del giro) con pose ×1,12 y hold ≥ 15 frames. — fuente: tokens.js,
  misiones/0001-fase2-rig-tadeo.md
- **Pausa natural de 0,3 s entre cortes** al quitar silencios: que no haya saltos
  bruscos. — fuente: orden de Fabian, cola del 29 nov 2026
  (afín a las «pausas de 0,2-0,5 s al cambiar de bloque» de SOUND_DESIGN_RETENCION.md §2)
- **Cortes duros, nunca fundidos lentos**, cada transición con su propio golpe de
  foley (un solo sonido repetido se lee como tic). Máximo 1-2 silencios dramáticos
  totales por Short, justo antes del giro. — fuente: BRANDING_KOREX.md §6,
  SOUND_DESIGN_RETENCION.md §4 (transiciones oficiales: barrido de tinta y flash-cut de papel; conflicto C4 resuelto)
- **Frame 0 se mueve** (empuje de cámara) y el hook se escribe completo desde el
  frame 0. — fuente: CLAUDE.md («The opening 2 seconds»)
- El giro cae en el 25-75 % del guion; `target_emotion` de alta activación y un solo
  beat `*` por guion. — fuente: CLAUDE.md (Rule 11), misiones/0001-sistema-videos-korex.md

## 7. Subtítulos palabra por palabra

- **Karaoke con timestamps reales del TTS** (`words.json` de `qw_korex`); si faltan,
  respaldo con **faster-whisper** (MIT). Nunca se quema un `.ass` aparte. — fuente:
  misiones/0001-sistema-videos-korex.md (Fase 1, `kx_captions.py`)
- Páginas de **2-4 palabras** (`CAPTIONS.minWords/maxWords`), sin cruzar comas,
  palabra activa invertida (PAPER sobre INK), 72 px peso 800. Franja **dentro de la
  zona segura** (y 1008-1248). — fuente: tokens.js, misiones/0001-sistema-videos-korex.md
- Las primeras ~7 palabras (la promesa) se pintan enteras desde el frame 0. —
  fuente: BRANDING_KOREX.md §4
- Captions en **una sola instancia global**, no dentro de un `<Sequence>` por
  escena (repintaba la primera palabra del vídeo). — fuente: BRANDING_KOREX.md §4

## 8. Mezcla de audio (FFmpeg)

- La mezcla final la hace FFmpeg: voz + música + SFX, con **ducking por
  `sidechaincompress`** contra la voz (attack 50 ms, release 300 ms) y máster a
  **−14 LUFS, −1,0 dBTP** en dos pasadas (`loudnorm`). — fuente:
  SOUND_DESIGN_RETENCION.md §1-2 y §5, misiones/0001-sistema-videos-korex.md (Fase 5),
  `korex_motion.py`
- Música a ~`0.06`, simple, 120-140 BPM, sin melodía protagonista; nunca compite
  con la voz. — fuente: BRANDING_KOREX.md §6, SOUND_DESIGN_RETENCION.md §3
- **SFX 0,1-0,3 s antes** del momento clave (giro, dato, remate), no encima. —
  fuente: SOUND_DESIGN_RETENCION.md §2
- Escuchar el audio **entero** antes de dar nada por bueno: estos fallos son
  silenciosos. — fuente: BRANDING_KOREX.md §9

## 9. Matriz de contenido

- **Cada sesgo/tema se cuenta en 7 videos: un ángulo por pecado capital** (siete
  pecados, siete ángulos distintos sobre el mismo sesgo). — fuente: orden de Fabian,
  cola del 29 nov 2026
- **El método de guiones** (cómo se escribe cada uno de esos ángulos) vive en
  [`misiones/metodo-guiones-tonyshev.md`](misiones/metodo-guiones-tonyshev.md)
  (lo crea otra PR; puede no existir aún en `master`).
- Antes de escribir un guion: diccionario mapache y firma de título
  (`IDIOMA_KOREX.md`); Paso 0 de outliers (`RETENTION_CHECKLIST.md`); saldo de vidIQ
  con `vidiq_balance` antes de cualquier llamada. — fuente: IDIOMA_KOREX.md,
  RETENTION_CHECKLIST.md, misiones/INSTRUCCIONES.md (regla 2)
- Nada de capturas de prensa falsas ni citas falsas de medios reales. — fuente:
  misiones/INSTRUCCIONES.md (regla 6)

## 10. Aprobación del guion

**Ningún video se produce sin el guion completo aprobado por Fabian en el chat,
antes de voz e imágenes.** Un mensaje ambiguo no es aprobación. Un guion largo =
una pregunta y un solo libro, nunca una lista de opciones. — fuente:
misiones/INSTRUCCIONES.md (regla 1) y orden de Fabian, cola del 29 nov 2026
(guion completo en el chat)

Después de producir: `py korex_qa.py output/<carpeta>` y hoja de contacto, no
archivos sueltos. — fuente: misiones/INSTRUCCIONES.md (regla 5), BRANDING_KOREX.md §9

---

## Conflictos entre fuentes (los decide Fabian, no esta guía)

| # | Conflicto | Qué manda hoy en el código | Decide |
|---|---|---|---|
| C1 | «Blanco y negro estricto» (BRANDING_KOREX.md §3, regla vigente del canal) frente al rojo DEBT ≤8 % de la biblia nueva | Rojo DEBT permitido solo en pizarra y número héroe, ≤8 %, nunca sobre Tadeo (`tokens.js`; Fase 1 lo aplicó «tal cual») | Fabian |
| C2 | Paleta de BRANDING_KOREX.md §3 (`#141414`, crema `#EFE7D6`, tres acentos por villano) frente a la paleta cerrada INK/PAPER/DEBT | `tokens.js` (INK/PAPER/DEBT) | Fabian |
| C3 | Tipografía: BRANDING_KOREX.md §4 dice Arial Black 900 en mayúsculas, `y=1500` | `tokens.js` y `fonts.js`: Archivo 800/900 + Permanent Marker; karaoke dentro de la zona segura | Fabian |
| C4 | **RESUELTA.** Transiciones: BRANDING_KOREX.md §6 lista tres cortes (iris, barrido de tinta, flash-cut); la biblia de la misión 0001 dice «solo dos transiciones oficiales» | Oficiales: las 2 de la biblia (**barrido de tinta** y **flash-cut**), decidido por Fabian el 2026-11-29. La biblia (misiones/0001, líneas 34 y 100) fija el número (2); los nombres salen de BRANDING_KOREX.md §6 menos el iris. La Fase 4 (PR #19, rama `feat/sistema-videos-korex-fase4`) implementa solo esas 2 (`Plantillas.jsx` ~148-175: `BarridoTinta`, `FlashPapel`). El iris seguía implementado en el legacy `motion_graphics/src/korex/KorexVideo.jsx` (rotaba cada 3.er corte) y se quita en esta PR (#23), el 2026-11-29. | Fabian |
| C5 | Longitud del guion: 140-155 palabras (spec del prompt maestro) frente a 165-185 (propuesta tras medir `qw_korex` a 2,97 palabras/s para llegar a 58 s) | Abierto en misiones/0001 («conflicto 2»); el mínimo de 58 s sí está en `upload_video` | Fabian |
| C4 | Transiciones: BRANDING_KOREX.md §6 lista tres cortes (iris, barrido de tinta, flash-cut); la biblia de la misión 0001 dice «solo dos transiciones oficiales» | Fase 4 de la misión 0001 (aún por construir); `KorexVideo.jsx` es LEGACY | Fabian |
| C5 | Longitud del guion: 140-155 palabras (spec del prompt maestro) frente a 165-185 (propuesta tras medir `qw_korex` a 2,97 palabras/s para llegar a 58 s) | El mínimo de 58 s está en `upload_video`; propuesta medida en `misiones/guion-piloto-58s.md` | **RESUELTA — 58 s, ~165–185 palabras, decidido por Fabian el 2026-11-29** |
| C6 | Música: SOUND_DESIGN_RETENCION.md fija parámetros de ducking; PALANCAS_2026.md no ve efecto medido en retención | Es marca, no palanca (`INDEX.md`); no se gasta tiempo optimizándola | — |

---

## Referencia aparte

Siguen vigentes como detalle; **ninguno se borra ni se mueve**:

- `motion_graphics/src/kx/tokens.js` — fuente de verdad del código (paleta, tipo, zona segura).
- `BRANDING_KOREX.md` — identidad, reparto, estilo visual y cómo pedir personajes y fondos.
- `IDIOMA_KOREX.md` — diccionario mapache y firma de título (obligatorio antes de un guion).
- `EDICION_GUIONES.md`, `RETENTION_CHECKLIST.md`, `GANCHO_SHORTS_2026.md` — guion, gancho y retención.
- `SOUND_DESIGN_RETENCION.md`, `VOZ_TTS_EMOCIONAL.md` — audio y voz.
- `STORYBOARD_KOREX.md`, `LATIDO_DEL_STORYBOARD.md`, `PERSONAJE_MODEL_SHEET.md` — planificación de planos y consistencia de Tadeo.
- `misiones/0001-sistema-videos-korex.md`, `misiones/0001-fase2-rig-tadeo.md`, `misiones/INSTRUCCIONES.md` — biblia de producción y reglas de la casa.
- `INDEX.md` — mapa de toda la documentación y conflictos conocidos.
