# MISIÓN 0001 — Fase 7: gate Día 0

Estado: en-curso · Rama: `feat/sistema-videos-korex-fase7` (apilada sobre `feat/sistema-videos-korex-fase6`) ·
Autor: Mijo · Ejecutor: Sonnet

## Objetivo
`kx_gate.py` pasa a ser la puerta oficial sobre un MP4 terminado: una orden
(`py kx_gate.py <video.mp4> …`) que mide el ARTEFACTO (no lo que el generador dice) y sale con
código 0 solo si todo pasa, y ≠ 0 con el motivo legible de cada fallo. Esta fase solo MIDE: no
toca el render, el manifest ni la composición.

## Criterios de aceptación ejecutables
1. `py kx_gate.py output/2026-11-29-kx-montaje/video.mp4 --words <words.json> --out misiones/evidencia/0001-fase7/f5`
   → piloto de la Fase 5 (58,6 s, audio mezclado), `gate.json` + hoja de contacto + hoja de poses;
   exit 0 si pasa, y si no, el motivo exacto de cada fallo.
2. `py kx_gate.py output/2026-11-29-kx-animatic/animatic.mp4 --words <words.json> --animatic …`
   → verde (animatic de la Fase 6; el flag relaja solo el sonido de máster).
3. Dos fallos inyectados sobre el render de la Fase 5, cada uno rojo y diciendo su motivo:
   (a) rojo DEBT > 8 % del frame, (b) audio retrasado ~600 ms. Salida y código en
   `misiones/evidencia/0001-fase7/rojo_*.txt`.
4. `py -m pytest -q tests` y `py scripts/verify.py --ci --base origin/master` verdes.

No tocar: Flow, Wan, subidas a YouTube, voz real de Fabian, `motion_graphics/src/kx/tadeo/`,
el render, el manifest.

---

## Parte A — Diseño (escrito antes de construir)

### A0. Interfaz
`py kx_gate.py <video.mp4> [--words words.json] [--guion scripts/X.json] [--out DIR] [--tramo] [--animatic]`
- Hace falta `--words` (timing exacto del TTS) o `--guion` (solo el texto: entonces la cobertura
  se mide y la deriva queda «no medida», sin fingirla). Sin ninguno, error de uso (exit 2).
- Escribe en `--out` (por defecto la carpeta del vídeo): `gate.json`, `contactsheet.png` y
  `hoja_de_poses.png`. Imprime una línea por check y una por fallo; exit 0 verde · 1 rojo · 2 uso.
- `--tramo`: el vídeo es un tramo recortado → relaja SOLO la duración mínima.
- `--animatic`: el vídeo es un animatic (voz sola, sin máster) → relaja SOLO el sonido de máster
  (LUFS y true peak). Duración, sincronía, color, movimiento, bucle y presencia de voz aplican.
- Los checks de píxeles reducen a 1080×1920 (vecino más cercano) lo que no lo sea, para que el
  animatic de 270×480 se mida con la misma geometría.

### A1. Un check por línea, su umbral y de dónde sale
| # | Check | Umbral | Fuente |
|---|---|---|---|
| 1 | Duración | ≥ 58,0 s | `misiones/INSTRUCCIONES.md` regla 4 y `youtube_api.upload_video(min_duration=58.0)` |
| 2a | Sync: cobertura de palabras | ≥ 90 % | `misiones/0001-fase5-sonido.md` criterio 2 y `kx_sonido.transcribir_y_comparar(min_coincidencia=0.90)` |
| 2b | Sync: deriva mediana por palabra | ≤ 150 ms | Fase 1, `evidencia/0001-fase1/gate.json → whisper.word_drift_ms_median` = 108 ms, ×1,4 de margen. **Decisión propia**: la cifra de la Fase 1 es el error de alineación del propio Whisper, no del vídeo. |
| 2c | Sync: deriva p90 por palabra | ≤ 250 ms | Fase 1, `… word_drift_ms_p90` = 160 ms, ×1,5; la Fase 6 midió un máximo de 208 ms sobre el mismo audio (`evidencia/0001-fase6/sync.json → whisper`). **Decisión propia** de margen. |
| 3a | Color: fuera de paleta | ≤ 0,05 % de píxeles | `kx_gate._palette_verdict` (Fase 1, 0,0338 % medido) |
| 3b | Color: rojo DEBT por frame | ≤ 8 % | `kx_gate.DEBT_MAX`, STYLE (rojo solo en la cifra) |
| 3c | Zona segura | texto oscuro fuera de 840×960 ≤ 0,05 % | `kx_gate.check_safe_zone` (Fase 1) |
| 4 | Movimiento | ningún tramo estático > 5 s | STYLE §6 «nada estático más de 5 s» |
| 5 | Bucle | media \|Δ\| frame 0 vs último ≤ 2,0 fuera de la franja del karaoke | `kx_montaje.LOOP_MAX_DIFF` (Fase 4) |
| 6a | Sonido: pista de audio | existe, y dura ± 0,5 s lo que el vídeo | propio (un MP4 mudo no sube) |
| 6b | Sonido: voz presente | la misma cobertura de 2a (Whisper oye las palabras) | Fase 5 criterio 2 |
| 6c | Sonido: LUFS integrado | −14 ± 1 LUFS | `kx_sonido.TARGET_LUFS`, `MASTER_TOL_LUFS` (STYLE §8) |
| 6d | Sonido: true peak | ≤ −0,8 dBTP | `kx_sonido.TARGET_TP` −1,0 + 0,2 de tolerancia (`medir_final`) |
| 7 | Hoja de poses | solo las 5 láminas aprobadas; **no decide** | Fase 2: decidido, confundido, orgulloso, explicando, asombro |

### A2. Cómo se mide cada cosa
- **Sync.** Whisper (`kx_captions.from_whisper`, modelo `small`, igual que Fase 1/5) sobre el MP4
  entero, con música y SFX. Las palabras oídas se normalizan como `kx_gate._norm`, los números
  0-99 pasan a palabras (`kx_sonido.num_es`) y los compuestos partidos se reúnen. Se emparejan
  contra `words.json` con `difflib.SequenceMatcher`; deriva = |inicio oído − inicio del TTS| por
  palabra emparejada. Un audio retrasado ~600 ms da una mediana de ~600 ms.
- **Color.** Reutiliza `kx_gate.check_palette` y `check_safe_zone` tal cual (6 fps). Sin manifest no
  hay cajas de personaje: la parte «color dentro de la caja del personaje» no se mide aquí (la
  hace `kx_montaje` con el layout) y el JSON lo dice.
- **Movimiento.** 2 muestras/s en gris reducido a 135×240 con **promedio de área** (el grano de
  película, independiente en cada frame, se promedia y casi desaparece). Se ignora la franja del
  karaoke (y 1008-1248): el karaoke cambia cada ~0,3 s en cualquier plano y volvería el check
  vacío. Un tramo es «estático» mientras la media de \|frame − frame ancla\| < 0,8 (0-255); al
  superarla, ese frame es el ancla nueva. Umbral **propio**, medido en el piloto: el grano solo
  da 0,34-0,50 y el menor movimiento real observado es ≥ 0,8. Falla si un tramo dura > 5,0 s
  (mide `último − ancla + 0,5 s`).
- **Bucle.** Frame 0 y último frame extraídos del MP4 → `kx_montaje.check_loop`.
- **Sonido.** `kx_sonido.medir_archivo` (ebur128) sobre el archivo entregado.
- **Hoja de poses.** `assets/kx_cast/tadeo/<pose>.png`; si no existe, `<pose>_1.png`
  (confundido y explicando solo tienen variantes). Imagen para revisión humana, sin veredicto.

### A3. Qué NO hace esta fase
No arregla nada de lo que encuentre (esta fase solo mide): un fallo del gate sobre el piloto es un
hallazgo para el guion/plantilla, no un bug del gate. No decide C4 ni C5. No sube a YouTube.
