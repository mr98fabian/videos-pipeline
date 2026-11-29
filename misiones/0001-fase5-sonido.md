# MISIÓN 0001 — Fase 5: cadena de voz, ducking y máster −14 LUFS

Estado: en-curso · Rama: `feat/sistema-videos-korex-fase5` (apilada sobre `feat/sistema-videos-korex-fase4`, PR #19) ·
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
