# MISIÓN 0001 — Fase 5: cadena de voz, ducking y máster −14 LUFS

Estado: en-auditoria · Rama: `feat/sistema-videos-korex-fase5` (apilada sobre `feat/sistema-videos-korex-fase4`, PR #19) ·
Autor: Mijo · Construcción: Opus

## Objetivo
Dar sonido a la ruta nueva de KoreX (`kx_montaje.py` → `KxVideo`): voz `qw_korex`,
música a ~0,06 con ducking contra la voz, SFX **solo en los beats del guion** y máster
a −14 LUFS / −1,0 dBTP en dos pasadas. Hasta hoy la ruta nueva llevaba solo la voz y la
única que mezclaba música y SFX era la LEGACY (`korex_motion.py`).

## Criterios de aceptación ejecutables
1. `py kx_montaje.py --tramo 6 18` renderiza el tramo 6–18 s del piloto con la mezcla
   de `kx_sonido` (voz + música + SFX) y deja `video.mp4` con audio AAC 192k 48 kHz.
2. Whisper sobre **el MP4 renderizado** (no la voz bruta) confirma ≥ 90 % de las palabras
   de `words.json` del tramo (`transcripcion.json`).
3. LUFS integrado medido **sobre el MP4 final** = −14 ± 1; true peak ≤ −1,0 dBTP (±0,2)
   (`sound_report.json`).
4. Ducking medido: la música baja > 0 dB bajo la voz (`sound_report.json → ducking`).
5. SFX solo en tiempos de beat (`*` de `character_terms` y aterrizaje de la cifra del
   héroe), con el riser 0,1–0,3 s antes (`sound_report.json → sfx`); ninguno fuera.
6. `py -m pytest -q tests` y `py scripts/verify.py --ci --base origin/master` verdes; PR con CI verde.

No tocar: ni Flow ni Wan; `motion_graphics/src/kx/tadeo/`; la voz es solo la sintética `qw_korex`.

---

## Parte A — Diseño (escrito antes de construir)

### A1. Un módulo, una cadena
`kx_sonido.py` recibe manifest (`kx_montaje.build_manifest`) + guion + voz y produce el
audio final con **FFmpeg** (una sola cadena, sin `<Audio>` de Remotion en el máster).
Reutiliza de `korex_motion.py` la síntesis numpy (`sfx()`/`_synth()`, caché
`assets/cache/kx_sfx`), `_resolve_music()` (con respaldo al `assets/music` del repo
principal: el worktree no lo tiene) y `_sound_report()` (SFX vs voz). No se reinventa nada.

### A2. Cadena
```
voz ──┬──────────────────────────────────────────────┐
      ├─(sidechain)─► música (0,06, fade) ─ atk 50 ms / rel 300 ms ─┤
      └─(sidechain)─► bus SFX (×0,4) ──── atk 5 ms / rel 200 ms ────┤► amix ► loudnorm 2 pasadas ► AAC 192k 48 kHz
```
Pasada 1: `loudnorm=I=-14:TP=-1:LRA=11:print_format=json` mide (y vuelca de paso los stems:
voz, música cruda, música con ducking, SFX con ducking). Pasada 2: aplica con los
`measured_*` y `linear=true`. Después se mide el MP4 final con `ebur128` (el número
del reporte es el del archivo, no el de la pasada).

### A3. Qué es un beat (y nada más suena)
- **Giro**: escenas con `*` en `character_terms` (`kx_cast.is_beat`). Momento = frame de
  inicio de la escena (el flash-cut). Cues: `riser` que **termina 0,15 s antes** + `impact` en el momento.
- **Héroe**: `motion.hero.scene`. La cifra termina su count-up 18 frames tras el inicio
  de la escena (`COUNT = 18` en `Heroe`); el golpe de escala ×1,15 es ese frame.
  Cues: `riser` que termina 0,15 s antes + `pop` en el momento.
- Sin whoosh de transición, sin pop de CTA, sin pop en el frame 0: lo que el prototipo
  ponía en cada corte se quita. SFX en cada corte = ruido; el SFX es puntuación de los beats.
- Un beat fuera del tramo renderizado no suena en ese tramo (el reporte lo dice).

### A4. Ducking medido, no supuesto
Sobre stems en ventanas de 100 ms: (a) atenuación de la música = RMS(música cruda) −
RMS(música ducked) en ventanas con voz (> −30 dBFS); (b) música sin voz vs con voz.
Ambas > 0 dB. Más `sfx_vs_voice_db` de `korex_motion._sound_report`.

### A5. Tramo
`--tramo A B`: `remotion render --frames=A·30-(B·30−1)` + voz recortada al mismo tramo
(`atrim`) y los beats desplazados −A. El máster se mide sobre ese tramo.

### A6. `pipeline.py` (decisión al final, ver Reporte)
Solo se cambia `--voice qw_korex` a la ruta nueva si la producción sigue funcionando
de punta a punta; si no, queda documentado.

### A7. Pendientes que NO resuelve esta fase (los decide Fabian)
C4 (2 o 3 transiciones), C5 (largo del guion / 58 s), tono del trazador y velocidad de
la mano de la pizarra.

---

## Reporte de ejecución (Sonnet; auditado por Opus) · 29 nov 2026

**Qué se hizo**
- `kx_sonido.py` (nuevo): cadena FFmpeg de un solo grafo (voz + música con `sidechaincompress`
  atk 50 ms / rel 300 ms + bus de SFX duckeado) y máster `loudnorm` en dos pasadas; mide el
  ducking sobre stems y el LUFS/true peak sobre el archivo entregado; Whisper sobre el MP4.
  Reutiliza `korex_motion.sfx()/_sound_report()/_resolve_music()` (no hay síntesis nueva).
- `kx_montaje.py`: el render de Remotion sale mudo (`--muted`), `kx_sonido` hace el audio y se
  sustituye la pista con `-c:v copy`; flag `--tramo A B` (`--frames` + audio recortado igual,
  gate de paleta/zona segura con el desfase del tramo).
- `tests/test_kx_sonido.py` (9 tests, sin ffmpeg ni node) y evidencia en `misiones/evidencia/0001-fase5/`.
- SFX solo en beats: **giro** (`*` de `character_terms`, escena 5 → 21,4 s) y **héroe** (escena 3, cifra
  aterriza a los 18 frames → 11,1 s). Se quitó lo que el prototipo ponía en cada corte (whoosh) y el pop de CTA.

**Auto-verificación, un artefacto por criterio** (`misiones/evidencia/0001-fase5/`)
| # | Criterio | Artefacto | ✅/❌ |
|---|---|---|---|
| 1 | render del tramo 6–18 con la mezcla de `kx_sonido` | `py kx_montaje.py --tramo 6 18 …` → MP4 de 12,000 s (360 frames), AAC 192k 48 kHz (ffprobe); `gate.json` (`fails: []`, paleta `off 0,036 %`, `debt_max 2,9 %`, zona segura 0,0), `contactsheet.png` | ✅ |
| 2 | Whisper sobre el MP4 renderizado ≥ 90 % | `transcripcion.json`: 34/35 palabras = **97,1 %** (faltó «muchos», cortada en el borde del tramo); en la primera corrida 94,3 % (faltaban «dólares» y «muchos») | ✅ |
| 3 | LUFS −14 ± 1 y true peak | `sound_report.json → master`: **−14,4 LUFS**, true peak **−1,1 dBTP**, medidos con ebur128 sobre `video.mp4` (el AAC subía el pico a −0,9: la cadena baja el techo y repite) | ✅ |
| 4 | ducking > 0 dB | `sound_report.json → ducking`: música baja **10,2 dB** (mediana) con voz; sin voz vs con voz **12,9 dB** (76 ventanas con voz, 22 sin) | ✅ |
| 5 | SFX solo en beats, riser 0,1–0,3 s antes | `sound_report.json → sfx`: tramo = riser (termina a 0,15 s) + pop en 11,1 s (héroe). El giro (21,4 s) cae fuera del tramo: `beats_fuera_del_tramo`; `sound_report_completo.json` (audio del vídeo entero, sin render) lo muestra con riser 20,65 s + impact 21,4 s. SFX vs voz máx. −8,6 dB (completo) / −11,3 dB (tramo) | ✅ |
| 6 | pytest + verify + CI | `py -m pytest -q tests` → 160 passed, 1 xfailed; `py scripts/verify.py --ci --base origin/master` → VERDE; CI de la PR | ✅ (CI: ver PR) |

**Cosas medidas que conviene saber**
- **Música a 0,06:** sobre el mp3 tal cual (−22 dB de media) quedaba a ~−53 dBFS, inaudible. Se normaliza la pista a −14 LUFS antes de aplicar 0,06, así el 0,06 no depende de lo fuerte que venga el archivo. Aun así queda ~25 dB bajo la voz sin ducking y ~37 dB con ella: es un lecho, no una melodía. Si Fabian la quiere más presente, es subir `MUSIC_VOL` (una constante).
- **SFX:** con las ganancias del prototipo el impact llegaba a +3,4 dB sobre la voz (arranca justo en la primera palabra de la escena del giro). Impact 0,2 y ducking del bus ratio 4 lo dejan en −8,6 dB; el test lo fija (≤ −6 dB).
- **Whisper escribe «35» por «treinta y cinco»:** la comparación pasa los números 0–99 a palabras.
- El worktree no trae `assets/music` (ignorado por git, vive en el repo principal): `resolve_music` cae a ese repo. En una máquina limpia sin música la mezcla sale sin ella (no falla).
- La pista usada es `Barroom Ballet.mp3` (la primera del sorteo `korex30s`, igual que `korex_motion`); su licencia es la de `assets/music/manifest.json`, no se revisó aquí.

**`pipeline.py --voice qw_korex`: NO se cambia a la ruta nueva (decisión).** `kx_montaje.py` solo sabe montar el sobregiro: `PLAN_SOBREGIRO` está fijo y los tablero de pizarra salen de `kx_pizarra.SPEC` (Fase 3, con cues de palabras de ese guion; con otro guion lanzaría `ValueError`). Además arranca de una carpeta con `words.json`, no sintetiza. Cambiarlo hoy rompería la producción de cualquier otro guion. Se hace cuando la Fase 8 reescriba el guion y la pizarra salga del guion (`motion.pizarra`); hasta entonces `korex_motion.py` sigue siendo la ruta de producción y `kx_sonido` ya está listo para engancharse.

**Pendientes que NO se resuelven aquí (los decide Fabian):** C4 (2 o 3 transiciones), C5 (largo del guion / 58 s),
tono del trazador, velocidad de la mano de la pizarra.
