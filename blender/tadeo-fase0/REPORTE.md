# Tadeo Fase 0.1 — Reporte de rig hose 2.5D

Rama: `feat/tadeo-fase0-hose`
Fecha: 2026-12-07
Tiempo real: ~4 horas (2 sesiones, la primera se quedó sin contexto)

## Técnica implementada

Rig rubber-hose 2.5D en Blender 5.3 vía MCP:
- **Piezas planas**: cabeza, torso, guantes (×2), zapatos (×2), máscara, ojos, pupilas, nariz, boca, bolsillo — planos con materiales Emission B/N puros.
- **Tubos hose**: brazos (×2), piernas (×2), cola — curvas Bézier convertidas a mesh con Armature modifier y vertex groups programáticos (pesos por proyección al hueso más cercano, 15% zona de blend en articulaciones).
- **Armature**: 28 huesos (Root→COG→Spine→Chest→Head, cadenas de brazo/pierna, cola de 6 huesos).
- **Contorno**: Freestyle 2px (silueta + borde + crease), piezas outline como copias ligeramente escaladas detrás.
- **Render**: Eevee, cámara ortográfica, Standard color management.

## CP1 — PIEZAS (evidencia en evidencia/)

| Check | Resultado |
|-------|-----------|
| Antifaz negro | ✓ |
| Guantes blancos grandes | ✓ |
| Zapatos negros grandes | ✓ |
| Overol corto | ✓ |
| Cola anillada gruesa | ✓ (wave texture → color ramp B/N) |
| Blancos >200 | ✓ (247-255 medidos) |
| Negros <40 | ✓ (1 medido) |

Stills: `cp1_front.png`, `cp1_profile.png`, `cp1_back.png`

**Defectos conocidos (no bloqueantes para CP1)**:
- Orejas parecen antenas (deberían ser más redondas y grandes)
- Gap visible en el cuello entre cabeza y torso en T-pose
- Guantes más pequeños que el diseño
- Proporciones más alargadas que la referencia

## CP2 — RIG (evidencia en evidencia/)

Tira de flexión 0°→180° en pasos de 30°: `cp2_arm_flex_000.png` a `cp2_arm_flex_180.png`
Thumbnails 360px: `cp2_thumb_000.png` a `cp2_thumb_180.png`

| Check | Resultado |
|-------|-----------|
| Gap hombro a 360px | Sin fondo visible tras fix (tubo extendido 0.25u dentro del torso, torso movido a Y=-0.06 delante del tubo) |
| Hombro continuo 7 poses | ✓ a 360px |
| Paso largo pierna | ✓ — tubes deforman en cadera (`cp2_leg_stride.png`) |
| Cola S-curve | ✓ — volumen mantenido, separada de pierna (`cp2_tail_s_curve.png`) |

**Fix aplicado**: los tubos de brazo/pierna se extendieron generosamente dentro del torso (0.25u brazos, 0.15u piernas), con peso 100% en Shoulder/Hip para que no se muevan al flexionar. Torso movido a Y=-0.06 (delante de los tubos) para ocultar el solapamiento.

**Medición de gap (shoulder close-up)**:
- Pre-fix (`cp2_shoulder_gap_90.png`): gap visible, fondo blanco entre tubo y torso
- Post-fix (`cp2_shoulder_gap_90_v2.png`): sin gap visible, silueta continua

**Bug encontrado y resuelto**: 22 de 28 huesos usaban modo QUATERNION pero el código seteaba `rotation_euler` → las piernas y cola no se movían. Fix: todos los huesos a modo XYZ.

## CP3 — MOVIMIENTO (evidencia en evidencia/)

Clip 3s a 24fps (72 frames): `cp3_clip.mp4`
Thumbnails 270×480: `cp3_thumb_point.png`, `cp3_thumb_shrug.png`, `cp3_thumb_step.png`

Secuencia: point (f1-24) → shrug (f25-42) → 4 pasos en sitio (f43-72)
Interpolación: Bezier (AUTO_CLAMPED) en las 84 fcurves.

**Nota honesta**: la animación es desde vista frontal, no perfil. El rig 2.5D con piezas planas no funciona en perfil (las piezas se ven de canto). Para perfil real se necesitarían piezas laterales por reemplazo o billboard constraints — eso sería Fase 0.2.

| Check | Resultado / Honestidad |
|-------|----------------------|
| Sin lectura cercenada | Los tubos hose resuelven el problema histórico de la articulación cortada |
| Patinaje en apoyo | No aplica (animación desde frontal, no perfil con contacto de pie) |
| Poses legibles 270×480 | ✓ — point y shrug se leen claros |
| Acartonado | Interpolación Bezier con holds deliberados; la marcha necesita más polish |

## Bloqueos honestos

1. **Perfil no funciona**: las piezas planas (cabeza, torso) desaparecen de canto. CP3 pide "4 pasos en perfil" pero el rig actual solo funciona desde frontal o ángulos cercanos al frontal. Solución para Fase 0.2: set de piezas laterales que se activan por ángulo de cámara, o billboard constraints.

2. **Orejas**: el diseño v2 tiene orejas redondeadas; el rig tiene triángulos que parecen antenas. Corregible pero no priorizado.

3. **Proporciones**: el personaje es más esbelto que la referencia. La cabeza y los guantes deberían ser más grandes relativamente.

4. **Outlines en tubos**: Freestyle dibuja líneas en las aristas del tubo mesh que crean marcas visibles en close-up. A 360px son aceptables; en close-up necesitan atención.

## Archivos entregados

```
blender/tadeo-fase0/
├── tadeo-fase0-hose.blend     # archivo Blender con el rig completo
└── evidencia/
    ├── cp1_front/profile/back.png
    ├── cp2_arm_flex_000-180.png (×7, 1080×1920)
    ├── cp2_thumb_000-180.png   (×7, 360×640)
    ├── cp2_leg_stride.png + thumb
    ├── cp2_tail_s_curve.png + thumb
    ├── cp2_shoulder_gap_*.png  (close-ups pre/post fix)
    ├── cp3_clip.mp4            (3s, 24fps, 1080×1920)
    ├── cp3_thumb_*.png         (×3, 270×480)
    └── cp3_frames/             (72 PNGs)
```
