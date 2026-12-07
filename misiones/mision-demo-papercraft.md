# Demo Tadeo Papercraft — 5 segundos (parada temprana)

**Modelo:** Opus · **Repo:** Videos · **Worktree:** crear `Videos-papercraft` desde master, rama `feat/tadeo-papercraft`.
**Preflight obligatorio:** lee `misiones/preflight-papercraft.md` en este worktree antes de construir. Reglas duras: bucle visual (stills que TÚ lees y corriges tras cada paso), prohibido personaje desde primitivas, prohibido piezas SVG separadas que expongan fondo al rotar.

## Entrega de ESTA sesión: demo de 5 segundos
Objetivo: que Fabian vea cómo quedará Tadeo. Nada más que esto:

1. **Tadeo de papel desde su diseño aprobado** (referencias en `misiones/referencias/`): cuerpo continuo plano con textura del diseño; brazos, piernas y cola como **tubos hose()** (curva gruesa tinta + fina color, sin codos); guantes blancos grandes, overol corto, zapatos negros, cola anillada con volumen de papel. Squash con volumen conservado (s, 1/s), on-twos (12 fps).
2. **Callejón diorama B/N** en capas (fondo, edificios, farola, ATM, suelo) con sombras suaves y parallax ligero. Rojo solo si aparece deuda (en el demo no hace falta).
3. **Clip de 5 s** (1080×1920): Tadeo entra caminando de perfil (walk plantado: el pie apoyado no desliza, bob 3–7%), se detiene, mira a cámara y hace una reacción (sorpresa o saludo). Bucle visual: stills de cada paso + contact sheet que corriges antes de renderizar el clip.
4. **Verificación numérica:** pie apoyado sin deslizamiento (mide px/frame), Tadeo 60–80% del encuadre en la reacción, miniatura 270×480 reconocible (guárdala).
5. **Evidencia** en `blender/tadeo-papercraft/evidencia/` (o `papercraft/evidencia/` si usas three.js/Remotion): stills por paso, contact sheet, miniatura, `demo-5s.mp4`, y `REPORTE.md` con P1–P7 medido y costo real de la sesión.
6. Commit + push a `feat/tadeo-papercraft`. NO fusionar. Si algo falla, repórtalo de frente en REPORTE.md con la evidencia.

## Puerta (demo)
P1 silueta papel legible · P2 articulaciones leen tubo/papel, no cercenadas · P3 cola presente con volumen · P4 walk legible en perfil sin patinaje · P5 miniatura 270×480 reconocible · P6 identidad = diseño aprobado · P7 costo/tiempo medido.
