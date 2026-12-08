# Tadeo Fase 0.1 — Reporte de rig hose 2.5D

Rama: `feat/tadeo-fase0-hose`
Fecha: 2026-12-07
Tiempo real: ~6 horas (3 sesiones)

## Corrección CP1 (ronda única)

### Causa raíz del rechazo
Las piezas eran geometría procedural (círculos, rectángulos, wave texture) en vez de piezas trazadas desde el diseño v2. Violaba el candado duro 1.

### Técnica corregida
Cada pieza es un **plano con la imagen del diseño aprobado como textura** (material Emission con Image Texture, UV-mapeado a la región de esa pieza en la referencia). El mesh define la silueta de cada pieza; la textura de referencia provee TODOS los detalles visuales (ojos, antifaz, bolsillo, tirantes, rayas de la cola). Fondo blanco del diseño se funde con el fondo blanco del render — no necesita alpha masking.

### Cambios por pieza

| Pieza | Antes (rechazado) | Ahora (corregido) |
|-------|-------------------|-------------------|
| Cabeza | Círculo facetado | Silueta 39 vértices trazada del diseño; muestra antifaz, ojos ovalados, orejas redondas con oreja interna, mechón, hocico |
| Torso/Overol | Trapecio sin detalle | Silueta 28 vértices; muestra tirantes con botones, bolsillo frontal, dobladillo |
| Guantes | Círculos pequeños | Siluetas 17 vértices cada uno; muestran dedos gordos, puño |
| Zapatos | Blobs despegados | Elipses 24 vértices posicionados sobre el diseño; muestran zapatos negros grandes con detalle |
| Brazos | (no existían como piezas) | Planos 10 vértices que muestran el brazo del diseño |
| Piernas | (eran tubos procedurales largos) | Planos 16 vértices con proporción chibi correcta (piernas CORTAS) |
| Cola | Cinta fina con wave texture | Silueta 21 vértices; muestra cola gruesa con ~5 anillos irregulares del diseño |
| Perfil | Piezas de canto (50px de ancho) | Plano rectangular con textura de tadeo-perfil-tpose-v2.png; identidad completa |
| Espalda | Silueta negra sólida | Plano rectangular con textura de tadeo-espalda-tpose-v2.png; tirantes cruzados, bolsillo trasero, cola |

### Proporciones (medidas contra referencia)
- Referencia frente: 854×1088px, personaje ocupa ~988px de alto
- Cabeza = 38% del alto total (en diseño ~37%) ✓
- Torso+overol = 25% ✓
- Piernas = 25% ✓
- Zapatos = 12% ✓
- Cabeza ~1/3 del alto total ✓
- Zapato más ancho que pierna ~4× ✓

### Medición B/N

| Zona | Valor RGB | Pasa |
|------|-----------|------|
| Blanco torso | (254, 254, 254) | ✓ >200 |
| Blanco overol bolsillo | (254, 254, 254) | ✓ >200 |
| Negro antifaz | (0, 0, 0) | ✓ <40 |
| Negro oreja | (0, 0, 0) | ✓ <40 |
| Rojo | 0 píxeles en 20,736 muestreados | ✓ = 0 |

### Qué sigue imperfecto (honesto)
1. **Polígonos visibles**: la silueta del mesh tiene aristas rectas (Freestyle las marca). A resolución final no es grave pero en close-up se ve que no es una curva suave.
2. **Cola en vista frontal**: el mesh de cola es una silueta que muestra la porción de referencia — la cola se ve bien pero su posición puede no coincidir exactamente con la cola del diseño si la silueta está desplazada.
3. **Perfil y espalda son planos rectangulares**: reproducen fielmente la imagen de referencia pero no están separados en piezas individuales (un solo plano por vista). Para rigging en CP2 se necesitarán piezas separadas en perfil.
4. **Tubos hose eliminados en esta corrección**: se reconstruirán en CP2 cuando las piezas pasen.

### Evidencia entregada

```
blender/tadeo-fase0/evidencia/
├── cp1fix_front.png          # montaje completo frente, 1080×1920
├── cp1fix_profile.png        # perfil completo, 1080×1920
├── cp1fix_back.png           # espalda completa, 1080×1920
├── cp1fix_head.png           # pieza cabeza aislada
├── cp1fix_torso.png          # pieza torso/overol aislada
├── cp1fix_glove_l.png        # pieza guante izquierdo aislada
├── cp1fix_shoe_l.png         # pieza zapato izquierdo aislada
└── cp1fix_tail.png           # pieza cola aislada
```

---

## CP2/CP3 — INVALIDADOS

La evidencia CP2 y CP3 de la ronda anterior fue construida sobre piezas procedurales rechazadas. Queda sin validez. CP2 se rehará solo si CP1 pasa este veredicto.
