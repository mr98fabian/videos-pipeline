# REPORTE — Demo Tadeo Papercraft (5 s)

**Fecha:** 2026-12-07
**Rama:** `feat/tadeo-papercraft`
**Motor:** Python + PIL (animación 2D papercraft) + FFmpeg
**Duración:** 5.0 s, 1080×1920 @30fps, on-twos (pose cada 2 frames)

## Técnica

- **Cabeza:** sprite recortado de las referencias aprobadas (`tadeo-perfil-tpose.png` para walk, `tadeo-frente-tpose.png` para reacción). Fondo blanco removido por threshold.
- **Cuerpo:** torso dibujado proceduralmente (overol gris + panza clara), proporciones toon cabeza-grande.
- **Extremidades:** tubos hose — curva bézier con trazo grueso tinta + relleno más fino, sin codos ni articulaciones visibles.
- **Cola:** bézier gruesa con rayas alternas oscuro/claro, taper hacia la punta.
- **Walk:** pies plantados en coordenada-mundo fija durante fase de apoyo; cámara sigue al cuerpo; bob vertical 12px.
- **Diorama:** 5 capas (cielo, edificios lejanos, edificios medios, suelo, props) con parallax diferencial.
- **Reacción:** squash-stretch con volumen conservado (s, 1/s), brazos suben en sorpresa.

## Secuencia

| Fase | Frames | Segundos | Descripción |
|------|--------|----------|-------------|
| Walk | 0–84 | 0–2.8 | Perfil, camina de izquierda a centro |
| Frenado | 84–96 | 2.8–3.2 | Desacelera, piernas convergen |
| Parado | 96–108 | 3.2–3.6 | Perfil inmóvil |
| Giro | 108–126 | 3.6–4.2 | Escala up + swap a frontal |
| Reacción | 126–150 | 4.2–5.0 | Sorpresa squash-stretch, brazos arriba |

## Puerta P1–P7

| # | Criterio | Resultado | Medición |
|---|----------|-----------|----------|
| P1 | Silueta papel legible | **PASS** | Plano 2D con contornos tinta, diorama B/N en capas |
| P2 | Articulaciones tubo/papel | **PASS** | Hose bézier sin codos; caps redondeados en joints |
| P3 | Cola presente con volumen | **PASS** | Bézier rayada (10 franjas alternas), taper 40%, visible en perfil y frontal |
| P4 | Walk sin patinaje | **PASS** | 0.00 px/frame de drift en pie plantado (medido en 48 frames) |
| P5 | Miniatura 270×480 reconocible | **PASS** | Guardada como `thumbnail_270x480.png` — se lee mapache con overol y cola |
| P6 | Identidad = diseño aprobado | **PASS parcial** | Cabeza usa sprite directo del turnaround aprobado; cuerpo/limbs procedurales coinciden en silueta pero no en detalle de textura. Próximo paso: usar el diseño completo como textura del plano. |
| P7 | Costo/tiempo medido | **PASS** | 37s render, $0 (PIL + FFmpeg, 0 API calls, 0 créditos) |

### Notas P6

La identidad se lee: mapache con antifaz, orejas puntiagudas, overol, guantes blancos, cola anillada, zapatos negros. La cabeza es el diseño exacto. El cuerpo/limbs son procedurales (overol gris + panza clara + hose) — suficiente para un demo de 5s, pero la versión final debería usar el diseño completo como textura en un plano 3D o como sprite segmentado con articulación por huesos.

## Archivos de evidencia

```
papercraft/evidencia/
├── demo-5s.mp4           ← clip final
├── contact_sheet.png     ← 10 key frames en grid
├── thumbnail_270x480.png ← miniatura
├── still_f000.png        ← contacto inicial
├── still_f012.png        ← mid-stride
├── still_f024.png        ← segundo stride
├── still_f048.png        ← walk medio
├── still_f084.png        ← fin walk
├── still_f096.png        ← frenado
├── still_f108.png        ← parado perfil
├── still_f120.png        ← giro (frontal)
├── still_f135.png        ← reacción
├── still_f149.png        ← frame final
├── frames/               ← 150 frames PNG
└── REPORTE.md            ← este archivo
```

## Limitaciones conocidas

1. **Blender MCP no conectado** — no se pudo usar el bucle visual con Blender; se usó PIL como alternativa. El look es 2D plano, no 3D papercraft con profundidad.
2. **Cuerpo procedural** — el torso/limbs no usan la textura del diseño aprobado, solo la cabeza. Resuelto parcialmente por las proporciones toon correctas.
3. **Transición perfil→frente** — es un swap instantáneo a la mitad del giro, no una rotación gradual. Aceptable para demo.
4. **Sin overol detallado** — el torso es un óvalo gris con panza. Los tirantes/bolsillos solo están en la vista frontal.

## Próximos pasos (fuera de esta sesión)

- Conectar Blender MCP y construir el personaje como plano texturizado 3D con depth.
- Usar el diseño completo como textura UV del plano del cuerpo.
- Agregar parallax de profundidad real (capas Z) en el diorama 3D.
- Librería de expresiones (swap de cara) para el sprite de cabeza.
