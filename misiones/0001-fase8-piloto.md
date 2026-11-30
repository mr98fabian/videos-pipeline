# MISIÓN 0001 — Fase 8: piloto del sobregiro

Estado: en-auditoria (v1 sin listar: YtjRZoczjj0 · **v2 corregida sin listar: 3d1UF7LCiqQ**) · Rama: `feat/sistema-videos-korex-fase8` (apilada sobre `feat/sistema-videos-korex-fase7`, PR #26) ·
Autor: Mijo · Ejecutor: Opus

## Objetivo
Producir el piloto del sobregiro con el guion aprobado por Fabian, por la ruta nueva
(`kx_montaje.py` → `KxVideo` + `kx_sonido`), con el gate Día 0 en verde, y subirlo SOLO sin listar.

## Puerta dura (regla 1 de la casa)
Fabian aprobó el guion en el chat de la sesión principal: «apruebo el guion polito» (por
«piloto»), cita literal reenviada por esa sesión. El guion aprobado es el de la PR #24
(rama `docs/guion-piloto-58s`, `scripts/korex-sobregiro-cortesia.json`), traído aquí sin
cambios en el texto (`git checkout origin/docs/guion-piloto-58s -- scripts/... misiones/guion-piloto-58s.md`).

## Criterios de aceptación ejecutables
1. Voz `qw_korex` del guion aprobado → `output/2026-11-29-kx-piloto-sobregiro/voice.wav` + `words.json` (≥ 58 s).
2. Pizarra sin mano acelerada: `misiones/evidencia/0001-fase3/huella.json → mano_rapida == []`.
3. `py kx_montaje.py --out …/final --evid misiones/evidencia/0001-fase8/montaje` → `fails: []`.
4. `py kx_gate.py …/final/video.mp4 --words …/words.json` → GATE VERDE (exit 0).
5. Subida por `youtube_api.upload_video(..., privacy_status="unlisted", account="korex")`; si el OAuth da `invalid_grant`, se detiene y se dice.
6. `py -m pytest -q tests` y `py scripts/verify.py --ci --base origin/master` verdes; PR con CI verde.

## Reporte de ejecución (Opus) · 29 nov 2026

**Qué se hizo**
- Guion: el aprobado de la PR #24, sin tocar el texto (172 palabras, 13 oraciones 1:1, giro al 39 %).
- Voz `qw_korex` nueva (Qwen3-TTS local, 536 s de síntesis): 59,5 s, 172 palabras con marcas por palabra.
- `kx_pizarra.SPEC` (propuesta de la PR #24, ajustada con los tiempos reales):
  - `mito` pasa a BLOQUEO.
  - `verdad` sigue en APROBADO: «OK» no tiene esqueleto, porque no hay K, y con «PASA» la mediana de ancho variable bajaba a 0,806, por encima del 0,8.
  - La raya de −$35 pasa a «sobregiro», =−$36 a «si» y ×3 a «chiquitas»; se quita COMPRAS.
  - Evidencia de la Fase 3 regenerada sobre la voz nueva.
- `Giro`: después del golpe sigue empujando ×1 → ×1,10 durante la escena, con un pulso corto cada 2 s. Es lo que pedía el hallazgo del gate de la Fase 7 (tarjeta quieta 7 s; STYLE §6 dice 5 s como máximo).
- `kx_montaje.PILOT` y `kx_pizarra.PILOT` apuntan a la carpeta de la voz nueva. Evidencia de la Fase 5 (tramo 6-18 s) regenerada.
- `tests/test_kx_sonido.py`: el momento del héroe se compara con `abs=1e-3`. `beats()` redondea a 4 decimales; antes pasaba por casualidad.

**Auto-verificación, un artefacto por criterio**
| # | Criterio | Artefacto | ✅/❌ |
|---|---|---|---|
| 1 | voz del guion aprobado ≥ 58 s | `output/2026-11-29-kx-piloto-sobregiro/words.json`: 172 palabras, última termina en 59,49 s | ✅ |
| 2 | pizarra sin mano acelerada | `misiones/evidencia/0001-fase3/huella.json → mano_rapida: []`. Antes eran 4 elementos (hasta ×2035); ahora la escala máxima es ×2,94 (APROBADO), por debajo de ×3 | ✅ |
| 3 | montaje sin fallos | `misiones/evidencia/0001-fase8/montaje/gate.json`: `fails: []`, render 111,7 s, −14,6 LUFS / −1,1 dBTP, ducking 10,0 dB, 4 SFX, Whisper 100 %, bucle 0,829 | ✅ |
| 4 | gate Día 0 en verde | `misiones/evidencia/0001-fase8/gate/gate.json` + `contactsheet.png` + `hoja_de_poses.png`: 59,5 s, Whisper 100 % (deriva mediana 130 ms / p90 170 ms; umbrales 150/250), DEBT máx 3,7 %, fuera de paleta 0,03 %, racha estática máx 4,5 s, bucle 0,41, −14,6 LUFS → GATE VERDE, exit 0 | ✅ |
| 5 | subida sin listar | Primer intento: `invalid_grant`, y me detuve. Fabian apartó el token vencido (`token_korex.old.json`) y me pidió hacer el login yo. Consentimiento OAuth en Chrome sobre la cuenta de marca KoreX: `channels.list(mine)` devuelve «KoreX \| La Resistencia Financiera». Subida → **`YtjRZoczjj0`**, https://youtube.com/watch?v=YtjRZoczjj0, `privacy=unlisted`. `track_video.py` lo registró en `video_log.csv` | ✅ |
| 6 | pytest + verify + CI | `py -m pytest -q tests` → 187 passed, 1 xfailed; verify y CI: ver PR | ✅ |

**Subido SIN LISTAR:** `YtjRZoczjj0`, https://youtube.com/watch?v=YtjRZoczjj0. Lo pasa a público Fabian a mano, después de revisarlo.

**Notas**
- `character_terms` del guion aprobado todavía dice `*bruja/malvada` en el giro. No sale en pantalla porque `PLAN_SOBREGIRO` lo monta como `giro` (tarjeta).
- Mientras el héroe ($35) está en pantalla se siguen trazando −$1, −$35 y la raya, igual que en la Fase 4. Al volver a la pizarra ya están hechos y =−$36 se dibuja en vivo.
- C4 (2 o 3 transiciones) y el tono del trazador siguen abiertos.

## Correcciones de la auditoría de Mijo (29 nov 2026) y revisión cuadro por cuadro

Rama rebasada sobre `origin/master` (con F4-F7, #23, #24 y #25 ya fusionadas), orden de Fabian.
Guion aprobado (172 palabras), voz `qw_korex` y `APROBADO` sin tocar.

**C1–C4**
| # | Corrección | Dónde |
|---|---|---|
| C1 | `cargo` «+$35» → «-$35» ($5 − $6 = −$1; −$1 − $35 = −$36). Nota de corrección en `guion-piloto-58s.md` sin cambiar el guion. | `kx_pizarra.py` SPEC y comentario; prosa de este reporte |
| C2 | El karaoke se invierte (texto PAPER) en las escenas INK (Giro, 22,0–29,9 s); contorno del tono contrario siempre; en los cuadros de transición (barrido y flash) la página va sobre placa PAPER y opaca. | `KxCaptions.jsx` (`darkMs`, `plateMs`), `KxVideo.jsx` (`darkRangesMs`, `plateRangesMs`) |
| C3 | `markerAt`: al retirarse se funde (400 ms) y vuelve **viajando** desde su lado de reposo mientras aparece (campo `a`). Además: la X/raya empieza por el extremo más cercano al marcador y, si el hueco no da para viajar, el elemento anterior se acelera (≤ ×3) o el siguiente arranca ≤ 100 ms tarde. | `trazo.mjs`, `KxPizarra.jsx` |
| C4 | Fila 1·F8 de `cola.md` → «subido sin listar YtjRZoczjj0» (+ la v2). | `misiones/cola.md` |

**Tres chequeos nuevos** (tests en `tests/test_kx_revision_cuadros.py` y en el gate Día 0, `kx_gate.py --props`):
- **karaoke** — en cada cuadro con karaoke mide cuánto texto de su página se ve en la franja (y 1008–1248) contra el fondo de su entorno; falla con segundo y cuadros si se ve < 60 %. Calibrado sobre la v1: mediana 1.804 px/letra, Giro ≤ 997. Sobre la v1 da rojo en 22,07–29,97 s y en 9 barridos de 2–4 cuadros.
- **marcador** — pista cuadro a cuadro con el mismo `markerAt` sobre el manifest renderizado: falla si salta > 240 px/cuadro (`vmax × maxScale`), si aparece/desaparece opaco, si la mano de **cualquier** tablero pasa de ×3, o si un elemento se dibuja tras el corte de su escena.
- **cuenta** — `kx_pizarra.check_cuenta`: cada ecuación cierra y cada cifra sale de una frase del guion («cinco dólares», «café de seis», «treinta y cinco dólares»). Corre antes de renderizar (`kx_pizarra`, `kx_montaje`) y en el gate.

**Pase de visión** (1 cuadro/s, 60 cuadros en 3 hojas + contactsheet). Hallazgos y arreglo:
1. 22–30 s · karaoke INK sobre la tarjeta INK del Giro (C2) → invertido.
2. 4,0 / 15,6 / 22,0 / 29,9 / 34,8 / 38,2 / 43,3 / 47,4 / 53,2 s · durante el barrido de tinta y el flash las palabras pendientes se perdían → placa PAPER en transición.
3. 38–43 s · tablero 2 con la mano a ×13 (SOBREGIRO) y ×18 (X): la X tenía 120 ms antes de DECLINAR; marcador a 600 px/cuadro → cues `mayoria` / `apagarlo` (mano ×2,8 y ×1).
4. 43,3 s · DECLINAR se seguía dibujando tras el corte de escena → `untilMs` (fin de escena) para el último elemento.
5. 9,8 / 10,2 / 40,1 s · marcador cruzando 230–320 px en un cuadro entre elementos → arranque por el extremo cercano + tiempo de viaje.
6. 17–18 s · `×3` pegado al karaoke de 3 renglones, el marcador tapaba «HICISTE» → `×3` junto a `=-$36`.
7. 42–43 s · chip «SIGUE A TADEO» tocando SOBREGIRO → tablero 2 bajado 60 px.
8. Los renders v2/v3 del worktree salieron sin música (`assets/music` no estaba enlazada) → junction y re-render v4.

v4: **cero hallazgos**; su imagen es la de v3 revisada (diferencia media 0,2/255 a 1 cuadro/s, solo grano).

**Gate Día 0 (v4)** — `misiones/evidencia/0001-fase8/gate/gate.json`: **VERDE, exit 0**. 59,5 s · Whisper 172/172 (deriva mediana 130 ms, p90 170) · −14,5 LUFS / −1,2 dBTP · color OK (DEBT máx 3,7 %) · racha estática 4,0 s · bucle 0,41 · karaoke 1.784 cuadros, 0 ilegibles (peor 61 % en 44,73 s) · marcador peor salto 211 px, mano máx ×2,94 · cuenta −$1, −$35, =−$36.
Evidencia regenerada: Fase 3 (`huella.json`, `props.json`, `gate.json`, contactsheet; `mano_rapida: []`), Fase 5 (tramo 6–18 s, ducking 10,5 dB) y montaje F8 (`fails: []`, ducking 10,0 dB, 4 SFX).
pytest 200 passed, 1 xfailed · `verify.py --ci --base origin/master` VERDE.

**Subida:** `youtube_api.upload_video(..., privacy_status="unlisted", account="korex")` → **`3d1UF7LCiqQ`** (https://youtube.com/watch?v=3d1UF7LCiqQ), título con «· v2» porque `_check_duplicate_title` bloquea el de la v1. Registrado en `video_log.csv` (`track_video.py`). YtjRZoczjj0 sigue sin tocar.

**Licencia de la música** — `assets/music/manifest.json`, `Barroom Ballet.mp3`: «FreePD (espejo github.com/0lhi/FreePD), CC0 1.0 - dominio publico», sin atribución. CC0 cubre YouTube, también monetizado. Dos matices: la fuente anotada es un espejo en GitHub, no freepd.com; y CC0 no impide que un tercero la registre en Content ID (no verificado aquí).

