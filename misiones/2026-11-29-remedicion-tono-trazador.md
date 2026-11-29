# Re-medición del tono del trazador (decisión de Fabian, 29 nov 2026)

**Decisión:** tono oscuro ≈ 0,70 para el trazador. **Resultado: ya está aplicado y basta.**
`T_OSCURO: 0.69` existe desde la misión 0006 (PR #12, 27 nov) en `kx_trazolib.py` (`TONOS`) y en
`TADEO_TONE` de `motion_graphics/src/kx/tokens.js`. No se añade nada. Con el código actual, **las 9
láminas cumplen §3.1 de tono** (≤ 0,030 de media y ≤ 5 % de superficie con error > 0,08).

## Cómo se midió

```
py kx_lamina.py decidido confundido orgulloso estafado grito explicando codicia asombro triunfo pointing
```

Con poses nombradas el trazador solo mide e imprime: no escribe `informe.json` ni el rig. Sí reescribe
`misiones/evidencia/0006/trazas/*.js`; el diff salió vacío salvo fin de línea (LF/CRLF) y se restauró con
`git checkout`. Sin regenerar láminas, sin tocar umbrales ni tonos. 2 min 30 s, 0 llamadas a la API.

## Antes / después (tono medio / superficie > 0,08)

«Antes» = tabla 3.1 original de `misiones/0006-trazador-laminas.md` (sin `T_OSCURO`). «0006 final» = la
tabla tras la decisión del 27 nov. «Hoy» = esta medición.

| Lámina | Antes | 0006 final | Hoy | §3.1 tono |
|---|---|---|---|---|
| decidido | 0,0215 / 3,1 % | 0,0147 / 3,5 % | 0,0147 / 3,5 % | cumple |
| confundido | **0,0335** / 3,3 % | 0,0270 / 3,7 % | 0,0269 / 3,6 % | cumple |
| orgulloso | 0,0280 / 2,9 % | 0,0244 / 3,4 % | 0,0242 / 3,3 % | cumple |
| estafado | 0,0261 / 3,7 % | 0,0236 / 3,3 % | 0,0235 / 3,2 % | cumple |
| grito | 0,0199 / 3,5 % | 0,0199 / 3,5 % | 0,0200 / 3,5 % | cumple |
| explicando | 0,0247 / 3,6 % | 0,0201 / 3,9 % | 0,0201 / 3,8 % | cumple |
| codicia | 0,0251 / 2,8 % | 0,0229 / 3,1 % | 0,0229 / 3,1 % | cumple |
| asombro | **0,0438 / 5,2 %** | **0,0355** / 4,3 % | 0,0153 / 3,3 % | cumple |
| triunfo | **0,0315 / 6,1 %** | 0,0220 / 3,0 % | 0,0203 / 2,4 % | cumple |
| pointing (no es de las 9) | **0,0383** / 4,6 % | **0,0301** / 3,6 % | 0,0299 / 3,5 % | cumple (margen 0,0001) |
| madre (referencia) | 0,0285 / 11,2 % | — | 0,0285 / 11,2 % | — (no usa `T_OSCURO`) |

Por qué cambia cada una:
- **`T_OSCURO` (0,69)** explica el salto «antes → 0006 final»: pies y anillos de la cola miden gris
  0,664–0,724 (mediana 0,682, 52 regiones) y `T_MASK` (0,64) se quedaba corto: error 0,05–0,08 en el 11–14 %.
- **`asombro`** baja a 0,0153 porque desde la regeneración del 27 nov su fuente es `regeneradas/asombro_api.png`
  (el peto ya no mide 219 contra `T_CREAM` 230). La tabla «0006 final» es anterior a esa regeneración.
- **`triunfo`** (0,0220 → 0,0203) y los restos de ±0,0002 vienen de los cambios del trazador hechos durante la
  regeneración (cierre de bolsas en el tapón, antifaz como par); la fuente de `triunfo` es la original.

## Diagnóstico

- **Ninguna lámina queda > 0,030.** `confundido`, la que daba 0,0335, queda en 0,0269 (margen 0,0031).
- **No hace falta 0,70.** El valor medido de las regiones oscuras tiene mediana 0,682; 0,69 ya queda por
  encima de ella y dentro del rango 0,664–0,724. Subirlo a 0,70 aleja el tono de la mediana sin un fallo
  que lo pida, y obligaría a regenerar `traza.js` y la huella de `parecido.json`. Propuesta: **mantener 0,69**.
- **Lo que sigue sin pasar no es tono:** `estafado`, `grito` y `codicia` (`panza` no medible: manos o brazos
  tapan el peto); `grito` además falla el sólido (rendijas junto a las manos); `triunfo` (8 anillos, pide 5–7).
  Eso ya está en la 0006 y espera decisión de Fabian (si `panza` tapada bloquea).
- **`pointing`** cumple por 0,0001: es frágil, pero no es una de las 9.

## Criterios

| Criterio | Evidencia |
|---|---|
| Re-medir §3.1 en las 9 sin regenerar ni tocar umbrales | comando de arriba; `git status` limpio tras restaurar trazas |
| Tabla antes/después | esta tabla |
| Causa concreta de toda lámina > 0,030 | ninguna queda > 0,030 |
| Propuesta de valor si 0,69 no basta | basta; se propone mantenerlo |
| `verify` verde | ver PR |
