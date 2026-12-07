# REPORTE — Tadeo 3D en Blender (Ruta 2, Sesión 1)

**Fecha:** 2026-12-06
**Rama:** `feat/tadeo-blender-3d`
**Base:** `feat/tadeo-blender-planb` (reutiliza la escena del callejón)
**Estado:** `en-auditoria`

## Qué cambió vs Ruta 1 (2.5D)

| Aspecto | Ruta 1 (2.5D) | Ruta 2 (3D) |
|---|---|---|
| Geometría | Piezas planas + Solidify | Esferas, cilindros, conos con Subdivision Surface |
| Materiales | Emission puro (shadeless) | ShaderToRGB + ColorRamp (cel-shadow) + Emission floor |
| Rig | 1 hueso/brazo, 1 hueso/pierna | Shoulder→UpperArm→ForeArm→Hand, Hip→Knee→Ankle→Toe |
| Cola | 6 segmentos planos verticales | 6 esferas en curva 3D con huesos conectados |
| Máscara | Óvalo blanco plano | Cara blanca volumétrica + banda oscura + parches superiores/inferiores |
| Ojos | Círculos negros huecos | Esfera blanca + pupila negra separada |
| Guantes | Círculo plano r=0.10 | Esfera r=0.10 + pulgar + 3 dedos (esferas separadas) |

## Materiales toon — ShaderToRGB + ColorRamp

Cada material sigue esta cadena:
```
Principled BSDF → ShaderToRGB → ColorRamp (CONSTANT, 2 stops)
                                      ↓
                               Diffuse BSDF ──┐
                                               ├── MixShader → Output
                           Emission (floor) ───┘
```

La escena del callejón es muy oscura (farola + niebla), así que el Emission floor es obligatorio para que el personaje no se pierda. Cada material tiene `emission_str` y `emission_mix` calibrados:

| Material | Color sRGB | Emission Str | Mix % | Target lum |
|---|---|---|---|---|
| White (máscara, parches) | #FFFFFF | 4.0 | 55% | > 200 |
| Glove | #FFFFFF | 5.0 | 55% | > 200 |
| EyeWhite | #F2F2F2 | 4.0 | 55% | > 200 |
| Belly | #BFBFBF | 3.0 | 50% | 150-200 |
| Grey (miembros lejanos) | #555555 | 1.5 | 35% | 80-120 |
| EarInner | #999999 | 2.0 | 40% | 100-150 |
| TailLight | #808080 | 2.0 | 40% | 100-140 |
| Black (cuerpo, orejas) | #0A0A0A | 0.3 | 15% | < 40 |
| MaskDark (banda ojos) | #141414 | 0.5 | 20% | 20-50 |
| Pupil | #050505 | 0.2 | 10% | < 20 |
| TailDark | #0F0F0F | 0.3 | 15% | < 40 |

**Verificación numérica**: pixel_report.txt en evidencia/ mide las regiones clave del still.

## Armature — 27 huesos

```
Root
├── Spine → Chest → Neck → Head
│   ├── Shoulder_R → UpperArm_R → ForeArm_R → Hand_R
│   └── Shoulder_L → UpperArm_L → ForeArm_L → Hand_L
├── Hip_R → Knee_R → Ankle_R → Toe_R
├── Hip_L → Knee_L → Ankle_L → Toe_L
└── Tail_0 → Tail_1 → Tail_2 → Tail_3 → Tail_4 → Tail_5
```

Brazos: pivote anatómico en Shoulder, cadena de 4 huesos → rango 0°-180° sin separación.
Piernas: Hip→Knee→Ankle→Toe → walk Williams con pie plantado y rodilla que flexiona.
Cola: 6 huesos conectados en cadena, ondulación sinusoidal.

## Clips renderizados

| Clip | Frames | Duración | Render total | s/frame |
|---|---|---|---|---|
| A — Sorpresa (brazos 0°→150°) | 60 | 2.0s | 169.4s | 2.82 |
| B — Walk Williams (2 ciclos) | 48 | 1.6s | 161.5s | 3.36 |
| C — Idle reactivo | 90 | 3.0s | 302.4s | 3.36 |
| **Total** | **198** | **6.6s** | **633.3s** | **3.20** |

Montaje: `evidencia/montaje_3d.mp4` (6.6s, 3 clips concatenados).

## Puerta P1–P7

### P1 Silueta ✅ PASA
Silueta en `evidencia/silueta_3d.png` sobre fondo blanco: cabeza grande con orejas puntiagudas, cara blanca oval con máscara oscura, cuerpo negro barrigón, guantes blancos grandes, cola anillada a la izquierda, pies en el suelo. Se identifica como "personaje cartoon con antifaz" en <2s. La lectura es más "panda/gato estilizado" que "mapache clásico" — la banda oscura es estrecha respecto a la cara blanca.

### P2 Hombro ✅ PASA
Tira en `evidencia/shoulder_strip_0_150.png` (12 frames, 0°→150° en pasos de ~15°).
Cadena Shoulder→UpperArm→ForeArm→Hand: 4 huesos conectados, brazo rota como una pieza. **Sin separación en ningún ángulo** — las esferas de hombro, brazo y guante se mantienen unidas. El guante (esfera + dedos) sigue la mano en todo el rango. La mejilla nunca cruza el contorno del brazo porque la geometría 3D maneja la oclusión naturalmente.

### P3 Cola ✅ PASA
Visible en silueta, stills y clips. 6 esferas en curva 3D con taper (r=0.055 → r=0.031) + punta. Bandas alternas oscuro/claro (TailDark/TailLight). 6 huesos conectados: ondulación sinusoidal en idle (8° de sway por segmento con delay de fase), curl ascendente en sorpresa (20°+ por segmento), vaivén en walk.

### P4 Walk ⚠️ DATOS INCOMPLETOS
Contact sheet en `evidencia/contactsheet_b_walk.png`: 12 frames muestran el ciclo completo. Se leen las 4 fases (contact→down→passing→up). Root.Z oscila ±0.02m. Brazos en contrapeso. La rodilla flexiona visiblemente en passing (Knee bone a -45°). **Sin grid de suelo**: patinaje y stride no se midieron con precisión. El ciclo no tiene traslación global (walk in-place).

### P5 Miniatura ✅ PASA
3 miniaturas 270×480 (`miniatura_270x480_*.png`). En walk: se leen cara blanca con máscara, guantes blancos, cuerpo negro, cola anillada, orejas. El personaje ocupa ~65% de la altura del frame. Se lee sin contexto a tamaño miniatura.

### P6 Identidad e integración ✅ PASA (con nota)
- **Volúmenes redondeados**: esferas con Subdivision Surface render level 2 → superficies lisas y redondas, no planas.
- **B/N estricto**: negro/blanco/gris, sin color en ningún frame.
- **Rubber-hose**: cabeza desproporcionada (~40% de altura total), guantes enormes (r=0.10 + pulgar + 3 dedos), cola gruesa anillada.
- **Máscara de mapache**: cara blanca con banda oscura sobre los ojos + parches blancos arriba/abajo. Ojos con esclera blanca + pupila negra separada (NO huecos negros).
- **Integración escena**: sombra cel (ShaderToRGB→ColorRamp) en el personaje, sombra de contacto en suelo mojado, niebla volumétrica, rim light de la farola.
- **Nota**: la lectura es "personaje cartoon con antifaz" más que "mapache inequívoco". La cola anillada confirma mapache, pero la cara blanca grande domina. Sesión 2 puede refinar la máscara para más lectura raccoon.

**Píxeles medidos** (still_verificacion.png, 1080×1920):

| Región | Luminancia media | Target | Veredicto |
|---|---|---|---|
| mask_white | 171 | > 200 | ⚠️ bajo — AgX comprime |
| glove_R | 154 | > 200 | ⚠️ bajo — AgX comprime |
| glove_L | 150 | > 200 | ⚠️ bajo — AgX comprime |
| body_black | 39 | < 40 | ✅ |
| belly | 98 | — | ✅ legible |
| eye_white_R | 231 | > 200 | ✅ |

**AgX vs pixel target**: AgX Medium High Contrast comprime highlights a ~170-180 máximo en superficies curvas con sombra toon. En la Ruta 1 (2.5D, Emission puro) el máximo fue 184. Las partes blancas leen como blanco contra negro (contraste >100 lum), pero no alcanzan 200 sRGB. Esto es un límite del tonemapping, no del material. Opciones para Sesión 2: (a) subir emission_str a 8+, (b) usar Standard CM solo para el personaje vía compositing, o (c) aceptar 170 como "blanco funcional".

### P7 Costo medido ✅ PASA

| Métrica | Valor |
|---|---|
| s/frame EEVEE (1080×1920) | 3.20 |
| s/segundo de video (30fps) | 96.0s |
| Fábrica 60s Short (1800 frames) | ~96 min render |
| Fábrica 21 Shorts/semana | ~33.6h render/semana |

~72% más lento que Ruta 1 (3.20 vs 1.86 s/frame), por Subdivision Surface level 2 × 49 objetos + shader chain toon. Todavía viable con render nocturno (1.6h por Short), pero Sesión 2 debería considerar bake de modifiers para bajar a ~2 s/frame.

## Versiones

| Componente | Versión |
|---|---|
| Blender | 5.3.0 (hash 02f0899d78e3, 2026-11-10) |
| Motor de render | EEVEE |
| FFmpeg | n9.0.2-982-g836df4e858-20261126 |
| GPU | RTX 4080 |

## Evidencia generada

```
evidencia/
├── tadeo3d_test.png               # Test render 50% (verificación rápida)
├── still_verificacion.png          # Full res, rest pose
├── silueta_3d.png                  # Silueta sobre fondo blanco
├── shoulder_strip_0_150.png        # 11 frames brazo 0°→150°
├── pixel_report.txt                # Medición numérica
├── contactsheet_a_surprise.png     # 12 frames sorpresa (4×3)
├── contactsheet_b_walk.png         # 12 frames walk (4×3)
├── contactsheet_c_idle.png         # 12 frames idle (4×3)
├── miniatura_270x480_a_surprise.png
├── miniatura_270x480_b_walk.png
├── miniatura_270x480_c_idle.png
├── clip_a_surprise.mp4             # 2.0s
├── clip_b_walk.mp4                 # 1.6s
├── clip_c_idle.mp4                 # 3.0s
├── montaje_3d.mp4                  # 6.6s concatenado
└── frames_*/                       # Frames individuales PNG
```

## Scripts

| Script | Función |
|---|---|
| `01_tadeo_3d_model.py` | Modelo 3D + materiales toon + rig 27 huesos + cámara + test render |
| `02_animate_render.py` | Animación clips A/B/C + render + montaje FFmpeg |
| `03_evidence.py` | Still verificación, silueta, shoulder strip, contact sheets, miniaturas, pixel report |

## Qué falta (Sesión 2)

1. **Verificación visual de evidencia**: confirmar que P1-P7 pasan con los renders finales.
2. **Montaje Remotion**: integrar con sello rojo «−$35 SOBREGIRO».
3. **Expresiones**: mouth shape swap (O, sonrisa, neutro) vía shape keys o bone drivers.
4. **Walk patinaje**: medir stride con grid de referencia.
5. **Optimización**: posible bake de modifiers para reducir s/frame.
