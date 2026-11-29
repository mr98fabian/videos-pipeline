# MISIÓN 0001 — Fase 8: piloto del sobregiro

Estado: en-auditoria (subida bloqueada por OAuth) · Rama: `feat/sistema-videos-korex-fase8` (apilada sobre `feat/sistema-videos-korex-fase7`, PR #26) ·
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
  - La raya de +$35 pasa a «sobregiro», =−$36 a «si» y ×3 a «chiquitas»; se quita COMPRAS.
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
| 5 | subida sin listar | `youtube_api.upload_video(..., privacy_status="unlisted", account="korex")` → `google.auth.exceptions.RefreshError: invalid_grant`. **Me detuve ahí; no se tocó ningún token.** | ❌ bloqueada |
| 6 | pytest + verify + CI | `py -m pytest -q tests` → 187 passed, 1 xfailed; verify y CI: ver PR | ✅ |

**Bloqueado esperando a Fabian:** reautorizar el OAuth del canal KoreX (`token_korex.json`, `invalid_grant`). El vídeo listo para subir está en
`output/2026-11-29-kx-piloto-sobregiro/final/video.mp4` (gate verde). Con el token renovado, la subida es una sola llamada
(título y descripción del guion aprobado, `privacy_status="unlisted"`, `account="korex"`).

**Notas**
- `character_terms` del guion aprobado todavía dice `*bruja/malvada` en el giro. No sale en pantalla porque `PLAN_SOBREGIRO` lo monta como `giro` (tarjeta).
- Mientras el héroe ($35) está en pantalla se siguen trazando −$1, +$35 y la raya, igual que en la Fase 4. Al volver a la pizarra ya están hechos y =−$36 se dibuja en vivo.
- C4 (2 o 3 transiciones) y el tono del trazador siguen abiertos.
