# C4: quitar el iris del código (corrección tras auditoría de la PR #23)

## Estado
- C1 (STYLE.md fila C4 + «resuelto»): hecho. Se quitó «no hay código que quitar»; ahora dice que la Fase 4 (PR #19) implementa solo las 2 y que el iris seguía en el legacy `KorexVideo.jsx` y se quita en esta PR.
- C2 (`KorexVideo.jsx`): hecho. Fuera `"iris"` de `KX_TRANSITIONS`, la rama `variant === "iris"` con la máscara `kxiris`, y su SFX (`whoosh.mp3`, vol 0,4). JSX compila (esbuild, exit 0). Sin render.
- C3 (`BRANDING_KOREX.md` §6): hecho. «Dos cortes duros rotando», fila Iris eliminada, nota ajustada.

## Ciclo de transiciones
- Antes: `KX_TRANSITIONS = ["iris", "inkSweep", "flashCut"]`; el corte i usa `i % KX_TRANSITIONS.length` (3): iris, barrido, flash, iris... El SFX usa el mismo índice.
- Después: `["inkSweep", "flashCut"]`; mismo cálculo con `.length` = 2: barrido, flash, barrido... (SFX paper / impact). No había un 3 fijo.

## git grep -n -i iris (todo el repo, tras el cambio)
```
BRANDING_KOREX.md:143:> Nota (C4, 2026-11-29): el iris queda fuera ... (nota explicativa)
STYLE.md:191:| C4 | ... (fila de la decisión, menciona el iris) ...
misiones/0001-fase2-rig-tadeo.md:41:   a la izquierda. Sin iris.        (iris del ojo de Tadeo, no la transición)
misiones/0001-fase2-rig-tadeo.md:50:Lo que NO es Tadeo: sin ropa, sin colores, sin iris, ... (ojo)
motion_graphics/src/korex/KorexVideo.jsx:285:// TRANSICIONES rubber-hose (regla 4): barrido de tinta y flash-cut blanco (C4: sin iris).
```

## git grep -n -i iris -- '*.jsx' '*.js'
```
motion_graphics/src/korex/KorexVideo.jsx:285:// TRANSICIONES rubber-hose (regla 4): barrido de tinta y flash-cut blanco (C4: sin iris).
```
Solo queda un comentario; ninguna referencia en código. Antes había 8 en el JSX (:27, :285, :288, :296-310, :515).

## Otros archivos tocados
- `korex_engine.py`: solo el docstring (línea 25) «iris / barrido / flash» pasa a «barrido / flash». Sin cambio de lógica.
- `HISTORIAL_MEJORAS.md`: entrada nueva.
- No se tocaron `Plantillas.jsx`, `KxVideo.jsx`, `index.jsx` ni `korex_motion.py` (ninguno referencia el iris).
