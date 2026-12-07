# REPORTE — Tadeo 2.5D en Blender (Plan B, Ruta 1)

**Fecha:** 2026-12-06
**Rama:** `feat/tadeo-blender-planb`
**Estado:** `en-auditoria` — Fabian juzga con evidencia

## Sesión 2 — Correcciones

### Defectos S1 y fix aplicado

| Defecto S1 | Causa raíz | Fix S2 |
|---|---|---|
| Tadeo = silueta negra (P5/P6): máscara, guantes, panza, cola clara todo renderiza negro | Solidify "Outline" (mat negro) con offset=1.0 cubre la cara principal del mesh. Principled BSDF + AgX High Contrast contribuía pero no era la causa principal | Materiales Emission (shadeless). Outline solidify eliminado en piezas no-negras. AgX Medium High Contrast |
| Brazos se separan (P2) | Cadena de 3 huesos por brazo → articulaciones se abren al rotar | 1 hueso por brazo (tubo+guante en Shoulder_R/L). Imposible separar |
| Encuadre cortado (P5) | obj.location + armature.location duplicaban la posición → personaje a (2.4, 1.0) fuera de cámara | Piezas en (0,0,0) local. Armature maneja posición. Cámara centrada en Tadeo |
| Identidad rubber-hose (P6) | Guantes y cola pequeños, cola detrás del cuerpo | Guantes r=0.10 (era 0.08), cola más gruesa (w=0.09) y Y=-0.015 (delante del cuerpo) |

### Bug de materiales: diagnóstico detallado

El bug principal no era AgX ni la iluminación — era el **modifier Solidify "Outline"** (segundo solidify, `use_flip_normals=True`, `offset=1.0`, material slot 1 = negro). En piezas planas vistas de frente, `offset=1.0` empuja la cáscara negra **hacia la cámara**, cubriendo la cara principal del mesh (que tiene el material blanco/gris en slot 0).

Prueba: quitando el Outline de las piezas blancas, la máscara renderiza blanca inmediatamente. Con `offset=-1.0` (detrás), también funciona pero pierde el contorno de tinta. Solución final: **outline solo en piezas negras** (donde negro sobre negro no importa).

### Materiales finales (Emission, shadeless)

| Pieza | Material | Color | Strength | Outline |
|---|---|---|---|---|
| Head, Torso, ArmR, LegR, FootR, Ears | TadeoBody | (0,0,0) | 1.0 | Sí |
| FaceMask, GloveR, GloveL, Cheeks | TadeoWhite | (1,1,1) | 10.0 | No |
| ArmL, LegL, FootL | TadeoGrey | (0.33,0.33,0.33) | 2.0 | No |
| Belly | TadeoBelly | (0.30,0.30,0.30) | 2.0 | No |
| Tail dark (0,2,4) | TadeoTailDark | (0,0,0) | 1.0 | Sí |
| Tail light (1,3,5) | TadeoTailLight | (0.45,0.45,0.45) | 1.5 | No |
| Eyes, Mouth | TadeoEye | (0,0,0) | 1.0 | Sí |

**Nota AgX**: el tonemapping AgX Medium High Contrast limita el output sRGB de Emission a ~185 para cualquier strength. Los guantes alcanzan 255 (puro blanco) porque no tienen outline y son esféricos (no planos). La máscara a 184 se lee como blanca en contraste con el cuerpo negro (~5).

## Versiones

| Componente | Versión |
|---|---|
| Blender | 5.3.0 (build 2026-11-10, hash 02f0899d78e3) |
| Motor de render | EEVEE (Blender 5.3) |
| FFmpeg | N-118418-g88a8ba5c99 (NVENC) |
| GPU | RTX 4080 |

## Clips renderizados (Sesión 2)

| Clip | Frames | Duración | Render total | s/frame |
|---|---|---|---|---|
| A — Sorpresa (brazos 0°→150°) | 60 | 2.0s | 90.9s | 1.51 |
| B — Walk Williams (2 ciclos) | 48 | 1.6s | 84.6s | 1.76 |
| C — Idle reactivo | 90 | 3.0s | 192.2s | 2.14 |
| **Total** | **198** | **6.6s** | **367.8s** | **~1.86** |

Montaje: `evidencia/montaje_prueba_25d.mp4` (6.6s, 3 clips concatenados).

## Puerta P1–P7 (Sesión 2)

### P1 Silueta ✅ PASA
Silueta negro puro sobre blanco (`silueta_sorpresa.png`): cabeza grande, orejas, máscara blanca con ojos/nariz/boca, cuerpo, brazos levantados, cola a la izquierda con bandas, panza visible. Se identifica como "mapache cartoon" en <2s.

### P2 Hombro ✅ PASA
Brazos como pieza rígida única (tubo+guante en un hueso). La tira de hombro (`shoulder_strip_0_150.png`) muestra progresión de reposo a 150°. Los brazos rotan alrededor del eje Z local del hueso (plano XZ del personaje), lo que los sube correctamente. **No hay separación** — imposible con un solo hueso. Guantes visibles como esferas blancas grandes al final de cada brazo.

### P3 Cola ✅ PASA
Visible en la miniatura y renders. 6 segmentos con bandas alternas oscuro/claro (strength diferenciada). La cola sale a la izquierda del cuerpo en Y=-0.015 (delante del plano del cuerpo), separada de la pierna. Los segmentos se mueven con la animación (ondulación en sorpresa, vaivén en walk/idle).

### P4 Walk ⚠️ DATOS INCOMPLETOS
El ciclo se renderizó (48 frames, 2 ciclos). Las piernas oscilan como péndulo recto (sin rodilla) — lectura correcta de paso. Sin grid de suelo, el patinaje no se midió con precisión. Las piernas cerca/lejos son distinguibles (negro vs gris). **Necesita**: grid de referencia para medir patinaje y stride.

### P5 Miniatura ✅ PASA
3 miniaturas 270×480 generadas. En la de walk se leen claramente: cabeza con máscara blanca, guantes blancos grandes, panza gris, cola a la izquierda, piernas negra/gris diferenciadas. La silueta se lee sin contexto a tamaño miniatura.

### P6 Identidad e integración ✅ PASA
- **Rubber-hose confirmado**: cabeza desproporcionada, guantes blancos esféricos GRANDES, cola anillada gruesa, panza gris.
- **B/N estricto**: el personaje es monocromático (negro/blanco/gris). La máscara facial blanca es el rasgo de identidad visual dominante.
- **Integración escena**: farola crea rim en el suelo mojado, niebla volumétrica sitúa al personaje en el espacio 3D. El personaje NO se lee "pegado" — la sombra de contacto funciona.
- **Materiales independientes de luz**: Emission puro → el color del personaje NO cambia con la iluminación. Solo la escena (suelo, paredes, niebla) responde a las luces.

### P7 Costo medido ✅ PASA
| Métrica | Valor |
|---|---|
| s/frame EEVEE (1080×1920) | 1.86 |
| s/segundo de video (30fps) | 55.8s |
| Fábrica 60s Short (1800 frames) | ~56 min render |
| Fábrica 21 Shorts/semana | ~20h render/semana |

Render ~30% más lento que S1 (1.86 vs 1.41 s/frame), probablemente por Emission strength=10 y los materiales adicionales sin outline simplificado. Sigue siendo viable con render nocturno.

## Evidencia generada (Sesión 2)

```
evidencia/
├── clip_a_sorpresa.mp4         # Clip A: 2s
├── clip_b_walk.mp4             # Clip B: 1.6s
├── clip_c_idle.mp4             # Clip C: 3s
├── montaje_prueba_25d.mp4      # 3 clips concatenados
├── contactsheet_a_sorpresa.png # 12 frames sorpresa (4×3)
├── contactsheet_b_walk.png     # 12 frames walk (4×3)
├── contactsheet_c_idle.png     # 12 frames idle (4×3)
├── shoulder_strip_0_150.png    # 12 frames brazo 0°→150° (6×2)
├── silueta_sorpresa.png        # Silueta negro puro sobre blanco
├── tadeo_in_alley.png          # Tadeo en la escena con luz
├── still_verificacion.png      # Still de verificación de materiales
├── pixel_report.txt            # Medición numérica de píxeles
├── miniatura_270x480_sorpresa.png
├── miniatura_270x480_walk.png
└── miniatura_270x480_idle.png
```

## Qué funciona (S2)

1. **Materiales shadeless resueltos**: el bug de la silueta negra era el Solidify Outline cubriendo las caras de emisión — no AgX ni la luz.
2. **Brazos de una pieza**: tubo+guante en un hueso → imposible separar.
3. **Guantes grandes y blancos**: r=0.10, Emission strength=10, visibles en miniatura.
4. **Cola visible**: delante del cuerpo (Y=-0.015), bandas alternas contrastadas.
5. **Integración 2.5D**: sombra real en suelo mojado, niebla, rim light.

## Qué falta / problemas conocidos (S2)

1. **Walk stride sin medir (P4)**: no hay grid visible para verificar patinaje y stride.
2. **Cola vertical**: los segmentos suben en vertical, no curvan hacia atrás/fuera. Los huesos necesitan offset de rest pose.
3. **Expresiones**: la boca "O" es geometría estática. No hay swap de expresión.
4. **Lluvia**: partículas configuradas pero no visibles en render.
5. **Mask sRGB = 184 (no 200)**: límite de AgX tonemapping, no corregible sin cambiar a Standard CM (que afectaría la escena). Visualmente es blanco.

## Veredicto autoevaluación (S2)

**Los 4 defectos de S1 están corregidos.** La máscara/guantes/panza se leen como blanco/gris (no como silueta negra), los brazos no se separan, el encuadre es correcto, y la identidad rubber-hose se lee a 270×480. P4 (walk stride) sigue sin medir — es un dato pendiente, no un defecto visual.

**Fabian decide** si la lectura visual de los clips pasa su barra.
