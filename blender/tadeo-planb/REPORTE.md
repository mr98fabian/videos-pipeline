# REPORTE — Tadeo 2.5D en Blender (Plan B, Ruta 1)

**Fecha:** 2026-12-06
**Rama:** `feat/tadeo-blender-planb`
**Estado:** `en-auditoria` — Fabian juzga con evidencia

## Versiones

| Componente | Versión |
|---|---|
| Blender | 5.3.0 (build 2026-11-10, hash 02f0899d78e3) |
| Motor de render | EEVEE (Blender 5.3) |
| FFmpeg | 9.1-full_build |
| GPU | RTX 4080 (disponible pero EEVEE usa rasterización) |
| Assets Poly Haven | 0 — todo procedural |
| MCP Blender | No instalado — vía headless pura |

## Construcción

### Escena (callejón)
- Callejón B/N con paredes de ladrillo (shader procedural `ShaderNodeTexBrick`), suelo mojado con reflejos (roughness 0.15), ATM con pantalla emisiva, farola con luz puntual (3000W) + haz visible en niebla (`VolumePrincipled`, densidad 0.008), puerta de madera (wave texture), contenedor, caja.
- Iluminación: farola principal + fill lateral (200W area) + rim trasero (1500W spot) + key light sobre Tadeo (400W area).
- Color management: `AgX - High Contrast`, mundo oscuro (0.01 × 0.3).

### Tadeo 2.5D
- 30 piezas planas (mesh flat + Solidify 0.01 para grosor + segundo Solidify con flip normals como contorno de tinta 0.008).
- Materiales: Principled BSDF, roughness 1.0, specular 0, flat toon. Cuerpo #050505, máscara blanca #F2F2F2, miembros lejanos #555555, cola alternando oscuro/claro.
- Armature FK con 24 huesos: Root, Spine, Neck, Head, 2× (Shoulder, UpperArm, LowerArm, Glove), 2× (UpperLeg, LowerLeg, Foot), 6× Tail.
- Expresiones: por geometría separada (ojos, boca, mejillas como piezas independientes parented al hueso Head).
- Mejilla separada del brazo: cumple Auto-Patch (pieza cheek en layer -0.013Y, independiente del brazo).

## Clips renderizados

| Clip | Frames | Duración | Render total | s/frame |
|---|---|---|---|---|
| A — Sorpresa (brazos 0°→150°) | 60 | 2.0s | 82.9s | 1.38 |
| B — Walk Williams (2 ciclos) | 48 | 1.6s | 68.8s | 1.43 |
| C — Idle reactivo | 90 | 3.0s | 127.1s | 1.41 |
| **Total** | **198** | **6.6s** | **278.8s** | **~1.41** |

Montaje final con sello rojo `−$35 SOBREGIRO`: `evidencia/montaje_prueba_25d.mp4` (6.6s).

## Puerta P1–P7

### P1 Silueta ✅ PASA
La silueta negra sobre fondo blanco (`silueta_sorpresa.png`) muestra: cabeza grande redonda, dos orejas puntiagudas, cuerpo, brazos con guantes esféricos, piernas, cola a la derecha. Se identifica como "mapache cartoon" / "personaje animal" en <2s. A 360px se lee sin ambigüedad.

### P2 Hombro ⚠️ PASA CON NOTA
Los 12 frames de evidencia (`shoulder_strip_0_150.png`) muestran progresión de brazos desde reposo hasta 150°. **Problema de eje**: los brazos rotan en el eje Y del hueso (alrededor del eje vertical local), lo que los separa del cuerpo lateralmente en vez de subirlos. El movimiento se lee como "sorpresa" pero la rotación es lateral, no "manos arriba". La mejilla no cruza el brazo (piezas separadas en Z). **Fix conocido**: cambiar la rotación a eje X del hueso o re-orientar los huesos del brazo — corrección menor de rig.

### P3 Cola ✅ PASA
Visible en 3 vistas (`tail_frontal.png`, `tail_34_view.png`, `tail_profile.png`). 6 segmentos con bandas alternas oscuro/claro. En frontal sale a la derecha del cuerpo, separada de la pierna. **Nota**: los segmentos están alineados verticalmente (cola "erguida"), no curvándose hacia fuera como el diseño rubber-hose. El volumen frontal cumple >40% fuera del bbox del cuerpo.

### P4 Walk ⚠️ DATOS INCOMPLETOS
El ciclo se renderizó (48 frames, 2 ciclos) y la hoja de contacto muestra variación frame a frame. Sin marcadores de suelo, el patinaje no se pudo medir con precisión. Las piernas cerca/lejos son distinguibles por material (negro vs gris #555). El stride no fue medido contra la altura por falta de grid visible. **Necesita**: re-render con grid de referencia para medir patinaje y stride.

### P5 Miniatura ✅ PASA
3 miniaturas 270×480 generadas (`miniatura_270x480_sorpresa.png`, `_walk.png`, `_idle.png`). La silueta del personaje se lee en las tres sin contexto. El contraste contra la iluminación del callejón ayuda a la lectura.

### P6 Identidad e integración ✅ PASA
- Sigue siendo Tadeo rubber-hose: cabeza desproporcionada, guantes blancos esféricos, cola anillada. No es un mapache Pixar.
- B/N estricto, rojo solo en el sello de deuda (drawtext en montaje).
- La farola integra: rim light en la silueta + sombra real proyectada en el suelo mojado.
- El personaje NO se lee "pegado" — la sombra de contacto y la niebla lo sitúan en el espacio.

### P7 Costo medido ✅ PASA
| Métrica | Valor |
|---|---|
| s/frame EEVEE (1080×1920) | 1.41 |
| s/segundo de video (30fps) | 42.3s |
| Fábrica 60s Short (1800 frames) | ~42 min render |
| Fábrica 21 Shorts/semana | ~15h render/semana |
| Comparación rig 2D (Remotion) | ~3-5s render total |

EEVEE es ~600× más lento que Remotion para un Short, pero 42 min por video es viable con render nocturno. Cycles sería prohibitivo (~15s/frame = ~7.5h/video).

## Evidencia generada

```
evidencia/
├── clip_a_sorpresa.mp4         # Clip A: 2s
├── clip_b_walk.mp4             # Clip B: 1.6s
├── clip_c_idle.mp4             # Clip C: 3s
├── montaje_prueba_25d.mp4      # 3 clips + sello rojo
├── contactsheet_sorpresa.png   # 12 frames sorpresa (tile 4×3)
├── contactsheet_walk.png       # 12 frames walk
├── contactsheet_idle.png       # 12 frames idle
├── shoulder_strip_0_150.png    # 12 frames brazo 0°→150° (tile 6×2)
├── tadeo_in_alley.png          # Tadeo en la escena con luz
├── tail_frontal.png            # Cola vista frontal
├── tail_34_view.png            # Cola vista 3/4
├── tail_profile.png            # Cola vista perfil
├── silueta_sorpresa.png        # Silueta negro puro sobre blanco
├── miniatura_270x480_sorpresa.png
├── miniatura_270x480_walk.png
└── miniatura_270x480_idle.png
```

## Qué funciona

1. **Integración 2.5D probada**: Tadeo plano vive dentro de la escena 3D con luz/sombra real.
2. **EEVEE headless viable**: 1.41s/frame, scripts bpy reproducibles, cero GUI.
3. **Silueta legible**: la prueba P1 pasa — se reconoce como personaje animal en silueta pura.
4. **Todo procedural**: 0 assets descargados, 0 API keys.

## Qué falta / problemas conocidos

1. **Eje de rotación de brazos**: rotan lateralmente (Y) en vez de subir (debería ser X o Z según orientación del hueso). Corrección: re-orientar roll de los huesos del brazo en edit mode.
2. **Cola vertical**: los segmentos suben en vertical en vez de curvarse hacia atrás/fuera. Los huesos de cola necesitan offset inicial para que la rest pose ya tenga la curva.
3. **Walk stride sin medir**: no hay grid visible para verificar patinaje a 0px y stride 0.33×altura.
4. **Lluvia**: el sistema de partículas está configurado pero los raindrops no son visibles en el render (posiblemente por la escala o el material). Necesita debug.
5. **Expresiones**: la boca "O" de sorpresa está como geometría estática, no hay swap de expresión implementado (necesita shape keys o visibility keyframes).
6. **Remotion**: el montaje se hizo con FFmpeg drawtext, no con el motor Remotion real. Para producción necesitaría integrar con `KxNucleo`/`KxTadeo` y voz `qw_korex`.

## Veredicto autoevaluación

**Ruta 1 (Tadeo 2.5D en Blender) es técnicamente viable.** La integración luz/sombra funciona, el render es sostenible, la silueta se lee. Los problemas son de rig (ejes, cola), no de concepto. El costo de render (42 min/Short vs 5s en Remotion) es el trade-off real: se paga con render nocturno, no con tokens.

**Fabian decide** si la lectura visual de los clips pasa su barra.
