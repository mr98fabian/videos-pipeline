# MISIÓN 0012 — Misión A: Biblia de Tadeo + Rig v2 + escena de prueba

Rama `feat/rig-tadeo-v2` (desde `master` `05a8b52`). Orden de Fabian del
2026-12-01 (Fases 0–1 de la hoja de ruta «nivel película»). Código puro, sin
Flow, sin Wan, sin IA de vídeo; voz solo `qw_korex`.

## Objetivo

Que Tadeo deje de parecer un títere: animación limitada pose a pose con
librería de poses especiales (escuela *The Cuphead Show!*), probada en una
escena de 5–7 s comparable con el piloto F8 v2.

## Contexto — qué se reutiliza (Fase 0, punto 1)

| Pieza actual | Dónde | Uso en el rig v2 |
|---|---|---|
| Cuerpo por piezas trazado de la hoja madre | `motion_graphics/src/kx/tadeo/partes.jsx` + `traza.js` | **Base del dibujo.** Ya está descompuesto: cabeza, orejas, mechón, torso, brazos/piernas como tubos con perfil trazado, cola de 24 tramos, guantes, pies. No hace falta redibujar para la vista frontal. |
| Mangueras Bézier de largo fijo (IK de curva) | `tadeo/poses.js` (`_manguera`, `brazoGeo`, `piernaGeo`) | El esqueleto de extremidades del v2: objetivo = mano o pie. Añadido: objetivo explícito del tobillo por pierna (`objI/objD`). |
| Squash con volumen (`sx·sy = 1`) | `tadeo/acting.js` (`squash`) | Igual. |
| 10 expresiones, 4 miradas, 5 guantes, bocas trazadas | `poses.js`, `partes.jsx` | Entran tal cual al catálogo; se suman 2 expresiones, 4 bocas, 3 manos y 6 swaps de pie. |
| Láminas trazadas por pose (`kx_lamina.py`, `tadeo/laminas/`) | 5 poses | No se usan en el v2: son un dibujo entero por pose (no se articula). Quedan como referencia de pose. |
| Boil y silueta | `texture.jsx` (`BoilDefs`), `Tadeo.jsx` | Se reutilizan en la Fase 1 (boil sembrado on-twos). |

Prueba de que el rig neutro no cambió: `py kx_parecido.py` re-medido tras los
añadidos — IoU 0,9898 y todas las marcas idénticas; solo cambia la `huella`
del archivo (`misiones/evidencia/0001-fase2/parecido.json`).

## Criterios de aceptación ejecutables

Fase 0 (esta entrega):
1. Catálogos como datos: `py -m pytest -q tests/test_rig2_biblia.py` — 12
   expresiones, 9 visemas, 8 manos, 6 pies, 10 poses; cada pose es un objeto
   `Pose` completo que solo referencia swaps que existen en el dibujo.
2. Siluetas legibles: el mismo test mide la hoja commiteada (> 30 % de negro
   sólido en cada celda de silueta).
3. Rojo nunca sobre Tadeo: el test busca `DEBT` en `partes.jsx`.
4. Rig v1 intacto: `py kx_parecido.py` (IoU ≥ 0,98, marcas ±3 %).
5. `py -m pytest -q tests` y `py scripts/verify.py --ci --base origin/master` en verde.

Fase 1 (tras la aprobación de Fabian): los de la orden — determinismo
frame-a-frame, pies sin patinaje medido, cero `interpolate` lineal sobre
Tadeo, Tadeo 60–80 % del alto en la reacción, escena a sangre 1080×1920.

## Trabajo — Fase 0

### La Biblia (congelada, pendiente del visto de Fabian)

Datos en `motion_graphics/src/kx/rig2/biblia.json` (clave `biblia`):

- **Proporciones** (medidas de la hoja madre): alto 1000 u; cabeza ≈ 42 % del
  alto (2,4 cabezas); hombro (±132, 603), cadera (±133, 222), tobillo (±112, 90);
  brazo 235 u, pierna 137 u; grosores 59 / 68 u. Cabeza grande, cuerpo pera,
  piernas cortas: nunca alargar piernas para «estilizar».
- **Silueta**: orejas redondas separadas, antifaz + hocico crema, cola anillada
  detrás de la cadera, guantes de 4 dedos mayores que la muñeca, y en toda pose
  de acción los brazos FUERA de la masa del torso.
- **Línea**: exterior 7,3 u · interior 5,0 u · fina 3,6 u.
- **Paleta**: INK `#111111`, PAPER `#F4F1EA` y la recta INK→PAPER en Tadeo;
  DEBT `#C8102E` solo en el número de deuda, nunca sobre Tadeo.
- **Extremidades**: mangueras Bézier de largo fijo con taper (perfil trazado),
  IK de curva hacia mano o pie; nunca codos ni rodillas en ángulo.
- **Animación**: render 30 fps, personaje on-twos (15 fps efectivos), todo
  determinista (boil, springs y parpadeo = función pura de frame + semilla), y
  cero interpolación lineal.

### Formato `Pose` (datos)

```json
{ "id": "sorpresa", "root": {"x": 0, "y": 14, "rot": 0}, "torsoSquash": 1.14, "torsoLean": -6,
  "head": {"view": "frente", "tilt": 4, "look": "camara", "dy": 24},
  "armL": {"target": [-330, 760], "bend": 0.5, "handSwap": "garra", "handRot": 20, "layer": "delante"},
  "armR": {"…": "…"},
  "legL": {"target": [-100, 90], "footSwap": "puntillas"}, "legR": {"…": "…"},
  "tail": {"rizo": 0.9, "alza": 30, "spring": {"k": 0.18, "d": 0.72, "lag": 3}},
  "ears": {"i": -18, "d": -18, "spring": {"k": 0.18, "d": 0.72, "lag": 2}},
  "expression": "susto", "mouth": "susto" }
```

Unidades del rig (u, y hacia arriba, origen entre los pies). L/R = lado de
**pantalla**. `rig2/pose.js` (`poseAEst`) traduce una Pose al dibujo, función pura.

### Catálogos (swaps)

- **12 expresiones**: las 10 del rig + `susto` y `abatido` (★ en la hoja).
- **9 bocas/visemas** con su letra de Rhubarb: reposo X · cerrada A · MBP A ·
  FV G · abierta D · O E · sonrisa B · susto — · esfuerzo C. Nuevas en el dibujo:
  `mbp`, `fv`, `abierta`, `susto`, `dientes`.
- **8 manos**: abierta, puño, señala, palma, agarra + **pulgar, garra, relajada**.
- **6 pies**: plantado, punta, puntillas, talón, colgando, aplastado (swap del pie
  trazado: giro sobre talón/punta/tobillo y aplastado).
- **10 poses**: neutro, anticipación, sorpresa, desplome, señalar, encogerse,
  pánico, celebrar, caminar_contacto, correr_pasada.

Hoja de contacto: `misiones/evidencia/rig2/hoja_biblia.png` (render
`npx remotion still src/index.jsx KxRig2Hoja`).

## Decisiones de Fabian

**D1 · Vistas 3/4 y perfil (ambigüedad real de diseño).** Hoy solo existe la
vista frontal trazada. En la hoja (esquina inferior derecha) se ve la opción A.

- **A · Falso 3/4 por paralaje** (ya está en el rig, gratis): desplaza ojos,
  hocico y boca dentro del cráneo. Lee como «mira de lado» pero **no gira**; el
  perfil se rompe. Con A, Tadeo camina siempre de frente o en diagonal
  frontal, y «entra caminando» desde un lado se ve como un deslizamiento.
- **B · Cabezas y torso 3/4 + perfil dibujados como swaps nuevos**: láminas
  generadas con la API de Nano Banana que ya existe (misión 4, céntimos) y
  trazadas con `kx_lamina.py`, descompuestas en las mismas piezas. ~1 día más.
  Es la única forma de un caminar de perfil sin patinaje creíble.

Recomendación: **B** (la escena de prueba entra caminando: sin vista lateral el
anti-patrón «deslizarse sin ciclo» es casi inevitable).

**→ Fabian eligió B (2 dic 2026).** Mejor de lo previsto: la hoja madre ya trae
el turnaround (3/4 y perfil) a la misma escala que el frente, así que no se
generó nada (coste 0) — `kx_vista.py` lo traza directamente.

**D2 · ¿Tadeo habla? — RESUELTA: no, habla el narrador (Fabian, 3 dic 2026).** `STYLE.md` §1: «Tadeo no habla: hay un solo narrador en
off». La orden pide cerrar la escena con una frase en lip-sync. ¿Excepción
para esta prueba (el lip-sync queda como capacidad del rig) o la frase la dice
el narrador y Tadeo solo reacciona?

**Defecto visto en la hoja, para la Fase 1:** con squash fuerte (anticipación,
desplome) asoman costuras de pelaje en cuello y pecho, heredadas del rig v1.

## Reporte — Fase 0

- Catálogos y Biblia: `motion_graphics/src/kx/rig2/biblia.json`; adaptador
  `rig2/pose.js`; hoja `rig2/Hoja.jsx` (composición `KxRig2Hoja`).
- Añadidos en el dibujo (sin cambiar lo existente): `partes.jsx` (3 manos, 5
  bocas, swap de pie, `Pie` exportado), `poses.js` (objetivo de tobillo).
- Evidencia: `misiones/evidencia/rig2/hoja_biblia.png`.
- `py -m pytest -q tests` → 207 passed, 1 xfailed. `py kx_parecido.py` → OK
  (rig v1 idéntico).
- Estado: **PARADA de Fase 0**, esperando D1, D2 y el visto de la Biblia.

## Reporte — Fase 1 (rig v2 + escena de prueba)

**Vistas (D1 = B).** `kx_vista.py` recorta el 3/4 y el perfil de la hoja madre,
los reescala ×4 y los parte en CABEZA (cara fija de la vista, con párpado
dibujado para el parpadeo) y TORSO sin brazos ni piernas; en perfil el brazo
cercano y su guante se repintan con el tono de debajo. Los cortes son datos
(polígonos en `VISTAS`). Salida: `rig2/vistas.json` (≈ 1000 u de alto, la
escala del frente). Izquierda = espejo. Hoja: `evidencia/rig2/vistas_rig.png`
(frente · 3/4 · perfil · perfil espejo + 8 dibujos del caminar). Las expresiones
completas y el lip-sync viven en la vista frontal; en 3/4 y perfil la cara es la
del turnaround (anotado como límite).

**Esqueleto** (`rig2/Cuerpo.jsx`): mangueras Bézier de largo fijo con taper e IK
de curva hacia mano y pie (las de v1, enganchadas a las anclas de cada vista),
torso con squash que conserva volumen (`sx·sy = 1`) e inclinación sobre la
cadera, cabeza con swap de vista + tilt, cola y orejas con muelle sembrado,
sombra de contacto (se encoge con el salto) y sombra de cel (silueta al 20 %
recortada por un semiplano). Boil propio en dos (cambia cada 2 frames, 3
variantes sembradas).

**Pose a pose** (`rig2/timeline.js`): beats `{pose, frameIn, dur, easing,
anticipation, settle}` validados (anticipación 4-6, hold ≥ 6, nunca lineal);
acción superpuesta (cara → cabeza → torso/brazos +2); manos en arco; pies que
se levantan en arco al dar un paso; muelles SOLO en follow-through (panza +2,
orejas +2, cola +4 frames). Easings: in/out/inOut/inOutSine/outBack.

**Caminar y correr por distancia** (`rig2/clips.js`): el pie en apoyo está quieto
en el mundo por construcción; en vuelo viaja en arco al apoyo siguiente; bob
derivado de la fase (arriba en la pasada); brazos en oposición; swaps de pie
talón → plantado → punta → colgando. Idle: respiración con dos senos,
parpadeo sembrado cada 2-4 s, micro-miradas, cabeza siempre viva. Librería:
`idle, walk, run, jump, point, shrug, panic, celebrate` como funciones puras.

**Lip-sync.** Frase «¿Treinta y cinco dólares? ¿Otra vez?» con `qw_korex`
(pipeline `_qwen_tts`, clonando la muestra congelada). La alineación de whisper
salió rota (palabras solapadas), así que los cues salen de la propia señal:
energía en dos + fonemas del texto → `rig2/frase_cues.json` (29 cues).
Rhubarb no está instalado; bajarlo requiere tu permiso y daría cues más finos.

**Escena** (`KxRig2Escena`, 195 frames = 6,5 s, 1080×1920 a sangre): entra
caminando de perfil → se para (perfil → 3/4 → frente) → aparece «$35» →
anticipación → sorpresa (stretch, orejas arriba, boca O) → desplome con
anticipación de 4 (squash, slump, orejas caídas) → hold 12 → frase en lip-sync.
Cámara 1 → 1,06 en inOutSine.

### Aceptación medida (`py kx_rig2.py` → `evidencia/rig2/medidas.json`)

| Criterio | Medida |
|---|---|
| Pies sin patinaje en apoyo | 6 tramos de apoyo en la escena, desplazamiento máx. 1e-13 px; ciclo puro caminar/correr: 0 u |
| Personaje en dos | 0 frames impares distintos del par anterior |
| Determinismo | lógica idéntica en dos pasadas; frame 86 renderizado dos veces: mismo sha (`2958666d…`) |
| Tadeo en la reacción | 70,8 % del alto (silueta medida, frame 86) |
| Rojo | 0 % sin número; 2,6 % con «$35» (≤ 8 %), nunca sobre Tadeo |
| Cero lineal | sin `interpolate(` ni easing lineal en `rig2/` |
| Siluetas | `hoja_biblia.png` (10 poses) y `silueta_reaccion.png` |
| Tests | `py -m pytest -q tests` → 220 passed, 1 xfailed |

Evidencia: `escena_rig2.mp4` · `frame_entrada/reaccion/hold/narrador.png` ·
`escena_frames.png` (hoja) · `lado_a_lado.png` (piloto F8 v2 vs rig v2).

### Límites conocidos
- En 3/4 y perfil la cara no cambia de expresión (solo parpadea).
- La cola y los miembros en vista lateral son los tubos frontales: leen bien en
  movimiento, más planos en pausa.
- Costuras de pelaje en cuello y pecho con squash fuerte (heredado de v1).
- En la sorpresa Tadeo da un pequeño salto (los pies se despegan ~40 u): se ve
  como un brinco de susto, no como un fallo, pero no está pedido.

### D2 aplicada (3 dic 2026)
La frase la dice el **narrador en off** (`qw_korex`); Tadeo no mueve la boca:
escucha vivo (respira, parpadea, cabeza en micro-movimiento) y en «¿Otra vez?»
se encoge un poco más (cabeza y orejas, curva suave, sin cambiar de pose). El
lip-sync (`visemaEn`, 9 visemas, `frase_cues.json`) queda como capacidad del rig
sin uso en KOREX. `frame_lipsync.png` → `frame_narrador.png`; test nuevo
`test_tadeo_no_habla_en_la_escena`. Medidas iguales (patinaje 1e-13 px, 0 frames
rotos en dos, sha idéntico, 70,8 %).

---

## Rig v3 — rig esquelético profesional (orden de Fabian / investigación de Mijo, 3 dic 2026)

Misma rama (`feat/rig-tadeo-v2`), sin merge. El cambio D2 (narrador) se conserva.
Código nuevo en `motion_graphics/src/kx/rig3/`; rig v1 y v2 intactos.

### Fase A — núcleo (PARADA A)

**Arte (punto 4).** No se generó una hoja nueva: la hoja madre aprobada YA es la
hoja maestra B/N con turnaround (frente, 3/4, perfil) y expresiones, y está
vectorizada (`traza.js`, `vistas.json`). Generar otra traería deriva de diseño
justo lo que la investigación descarta. Coste 0. Si Fabian quiere manos, pies y
poses dibujados en hoja, se generan en la Fase B con la misma referencia.

**1 · Cuerpo deformable (LBS).** `rig.js`: el torso trazado (forma, panza,
sombras, halo, tinta, tapón, cuello) es una malla de puntos fija; cada punto
lleva pesos de los 2 huesos más cercanos (`raiz` → `lomo` → `pecho` → `cabeza`),
caída 1/(d+12)⁴, normalizados a 1, con ajustes manuales en `pesos.json`.
Deformación v′ = Σ wᵢ Mᵢ v: la piel de la articulación mezcla los dos huesos y
se dobla (línea de acción en C), nunca se separa. Squash con volumen en el lomo
(`sx·sy = 1`); la cabeza solo hereda el 35 %. Perfil: la misma máquina sobre el
torso trazado de perfil.

**2 · Extremidades.** IK analítica de 2 huesos (`ik2`), codo y rodilla con su
lado; la espina es una cuadrática que PASA por el codo y el tubo trazado de
siempre (`BrazoEspina` / `PiernaEspina` en `partes.jsx`) la recorre con la raíz
metida bajo el cuerpo: no se puede cortar. Rubber hose: estira hasta ×1,3 y
adelgaza por volumen. Pies planos en el suelo (el ángulo lo ponen los swaps).

**3 · Cola.** Cadena propia de 4 huesos sobre la espina trazada; cada hueso con
su muelle y 2 frames más de retraso que el anterior (la onda recorre la cola) +
coleo de moving hold; la textura de anillos sigue la espina (Catmull-Rom).

**5 · Timeline.** `actuacion.js`: canales con retraso, cadencia y curva propias
(ojos 0 en uno · cejas 0 · cara 2 · cadera 2 · piernas 2 · cabeza 3 · lomo,
pecho, brazos 4; panza, orejas, cola por muelle 4-6+). Curvas: inOut, out,
outBack y «extremo» (se pasa, SOSTIENE el extremo ~20 % y asienta). Manos y pies
en arco. Cuerpo en dos; un beat puede ir en uno (`paso: 1`, para correr/pánico).

**6 · Actuación.** Ojos 3 frames antes que la cabeza; cejas en su canal;
parpadeo sembrado; moving hold siempre (respiración, oreja que se mece, cola que
colea); smear: si la mano viaja > 22 u/frame, 2 guantes fantasma sobre su arco;
la cadera lidera; sombra de contacto que escala con la altura; los cambios de
pose ATERRIZAN en los acentos de la voz del narrador (`frase_cues.json →
acentos`: «dólares» frame 86 → recula; «vez» frame 120 → desplome).

**7 · D2.** Tadeo no habla: la escena no anima boca (test).

**8 · Desplome rediseñado** (`poses3.json`): cadera baja 62 u, rodillas dobladas
hacia fuera con pies planos plantados, columna en C (raíz +2°, lomo −4°, pecho
−6°), cabeza hundida 85 u, orejas caídas asimétricas, brazos con codo doblado y
manos relajadas sobre las rodillas, cola por el costado en una curva. En silueta
es UNA mancha (`siluetas.png`).

**Prototipo:** `KxRig3Proto` (170 f, idle → mira el «$35» → anticipación →
sorpresa con smear → recula en «dólares» → desplome en «vez» → moving hold) y
`KxRig3Caminar` (perfil por distancia) + `KxRig3Tira`.

### Medidas (`py kx_rig3.py` → `evidencia/rig3/medidas.json`)

| Medida obligatoria | Resultado |
|---|---|
| Patinaje | 6 apoyos, desplazamiento del tobillo 3e-14 u (cero) |
| Determinismo | lógica idéntica; frame 140 renderizado dos veces: mismo hash `45b35b13…` |
| Silueta sin huecos en articulaciones | 1 sola mancha en desplome, sorpresa y caminar; huecos: entre dedos ≤ 150 px y el espacio negativo brazo-torso del desplome (7.895 px, 0,4 % del cuadro, comprobado a ojo: no es una grieta) |
| Auditoría de curvas | 45 canales × beat, 0 lineales |
| Moving hold | 40 ventanas de 12 frames, 0 quietas |
| Ojos lideran | +3 frames en los 5 beats |
| Acentos del narrador | aterrizajes de pose en 86 y 120 = acentos 86 y 120 |
| Tiempo de render | 0,18 s/frame a 1080×1920 (170 f en 30,4 s, con arranque); still 6,4 s |
| Tests | `py -m pytest -q tests` → 233 passed, 1 xfailed |

Evidencia: `proto_rig3.mp4` · `caminar_rig3.mp4` · `proto_frames.png` ·
`siluetas.png` · `caminar_frames.png` · `tira_caminar.png` · `lado_a_lado.png`
(piloto F8 v2 · rig v2 · rig v3).

### Límites vistos (iteración 1)
- En el desplome asoma una pequeña rotura de la tinta del hombro donde la piel
  del cuello se mezcla con el pecho; se corrige con una regla de `pesos.json`.
- El perfil del caminar sigue teniendo cara fija (solo parpadea).
- La pose de anticipación usa la expresión «decidido» (ojos entrecerrados).

**Estado: PARADA A.** Fabian juzga fluidez / sin cercenar / sin acartonamiento.
Iteración 1 de 2 permitidas antes de reportar alternativa.

### Fase A — iteración 2 (orden de Fabian, 4 correcciones)

1. **Hombro del desplome sin mella.** `pesos.json`: los puntos de hombros y
   cuello (y ≥ 520 u) siguen a la cabeza en **rampa suave** (0 → 55 %, smoothstep
   entre y 520 y 640) en vez de pesos a saltos; `rig.js` admite ajustes en rampa.
   Con la cabeza hundida, los hombros caen con ella. Las orejas del desplome
   bajan a 20/28° para que no se despeguen. Silueta: 1 mancha.
2. **Sorpresa reencuadrada.** El número pasa a la franja alta de la zona segura
   (`numeroCaja`: x 48-888, y 288-548) y Tadeo se centra debajo (x 468, alto
   1130 px, suelo 1880). Manos arriba por encima de la cabeza (±180, 895 u),
   dentro de la zona segura y sin tapar la cara. Medida nueva
   `holgura_numero_px` (borde inferior del rojo → lo más alto de la silueta):
   37 / 76 / 78 / 74 px en los frames 54 / 60 / 66 / 86 (test ≥ 20).
3. **Counter-swing al caminar.** Cada brazo va contra su pierna (el lejano con
   la cercana) con **4 frames de retraso** (`caminar3(base, d, dBrazos)`, donde
   `dBrazos` es la distancia de 4 frames antes); amplitud ±86 u en arco: adelante
   sube 46 u y la mano gira, atrás se estira.
4. **C más vencida.** Desplome: raíz +8°, lomo −10°, pecho −14°, squash 0,86,
   cabeza hundida 112 u e inclinada −15°; la raíz se corre 90 u para que la
   cabeza quede en cuadro. Pies plantados y cola al costado.

| Medida | Iteración 2 |
|---|---|
| Patinaje | 6 apoyos, 3e-14 u |
| Hash de píxel (frame 140 ×2) | idéntico (`8eb60428…`) |
| Canales lineales | 0 de 45 |
| Silueta en máxima flexión | 1 mancha en desplome, sorpresa y caminar; huecos: entre dedos ≤ 135 px; espacio negativo brazo-torso del desplome 16.768 px (0,8 % del cuadro) |
| Moving hold | 0 / 40 ventanas quietas |
| Ojos lideran | +3 frames en los 5 beats |
| Render | 0,14 s/frame a 1080×1920 |
| Tests | 234 passed, 1 xfailed |

**Estado: PARADA A (iteración 2 de 2).** Si no pasa la barra, la siguiente
entrega es un reporte con propuesta alternativa, no otro parche.

### Fase B — biblioteca y correctivos (PARADA B)

Aprobada la Fase A por Fabian (3 dic 2026, «Aprobado, sigue a B»).

**Biblioteca: 20 poses como datos** (`rig3/poses3.json`: transforms de hueso,
objetivos IK, offsets de cabeza, swaps de mano/pie, cola y orejas). Especiales
(★, extremos): sorpresa, desplome, desplome_total, aplastado, pánico. Resto:
neutro, mirar, anticipación, recula, encogerse, señalar, celebrar, saltar_aire,
aterrizaje, orgulloso, pensar, asomarse, alivio, enojo, estafado. Hoja con
silueta negra sólida: `evidencia/rig3/fase_b/biblioteca.png`; las 20 son UNA
mancha.

**Correctivos por ángulo** (`rig3/correctivos.json`, se activan solos, peso
smoothstep en su banda):
- `codo_cerrado` / `rodilla_cerrada`: con la articulación cerrándose (125→80° /
  130→85°), la espina pasa de la curva por el codo a un **arco de curvatura
  constante con el largo del miembro** (rubber hose) y el tubo engorda un 4-6 %.
  El primer intento (empujar el codo hacia fuera) iba al revés: afilaba el codo;
  lo destapó la medida nueva.
- `hombro_alzado`: con el brazo por encima de 70° la raíz sube 16 u y se abre 10 u.
- Guarda dura en la pierna: la cadera nunca se acerca al tobillo a menos de medio
  largo de pierna. Y al aterrizar las piernas siguen la curva del beat como la
  cadera (llegan juntas; antes la cadera llegaba antes y doblaba la rodilla a 28°).
- **Medida nueva — no colapso:** radio de curvatura mínimo del tubo en la
  articulación / medio grosor (< 1 = el lado interior se pliega). Antes de
  corregir: 0,04 en el peor frame. Ahora: ≥ 1,02 en las 20 poses y en TODOS los
  frames de los 8 clips.

**Bucle correctivo con IA** (`kx_correctivo.py` → `rig3/swaps.json`): la parte
corregida (dibujo o generada con Gemini con la hoja madre de referencia,
`--generar`) se traza con el trazador de las vistas, se alinea a la parte del
rig y entra como **swap**: rig.js le pone a cada punto los pesos de los MISMOS
huesos (re-skin) y una pose lo pide con `"swaps": [...]`, que cambia a mitad del
movimiento de la cadera. Probado de punta a punta SIN gastar: el torso
retrazado desde la hoja madre (`--desde-hoja`) entra como swap en el desplome y
difiere del original en el 0,14 % de los píxeles (`swap_correctivo.png`): el
camino no mete salto. No se generó nada con IA porque, con los correctivos,
ningún momento se deforma mal; el `--generar` queda listo y anota su costo.

**Clips completos** (`rig3/clips3.js`), con la capa de actuación: idle, caminar
(en dos, por distancia), **correr** (en uno, zancada 440 u, vuelo, torso
adelantado, puños), saltar (anticipa → arriba recogido → aterriza aplastando →
asienta), señalar, encogerse, **pánico** (en uno), celebrar.
`KxRig3Clips` los encadena con marcas de suelo que corren al revés del paso
(se ve que el pie apoyado no patina): `clips_rig3.mp4`, `clips_frames.png`.

**Escena de prueba completa** (`KxRig3EscenaB`, 200 f, 1080×1920 a sangre):
entra caminando de perfil → se para → gira a frente (breakdown con la cabeza
aún girada) → ve el «$35» → anticipa → sorpresa con smear → recula en «dólares»
(frame 110) → desplome en «vez» (frame 144) → moving hold, con la voz del
narrador `qw_korex` en off (Tadeo no habla). `escena_rig3.mp4`,
`escena_frames.png` y **`lado_a_lado.png`: piloto F8 v2 · rig v2 · rig v3**.

| Medida (Fase B) | Resultado |
|---|---|
| Poses en biblioteca | 20 (5 especiales), todas 1 mancha en silueta |
| No colapso (radio/medio grosor) | ≥ 1,02 en 20 poses y 8 clips |
| Correctivos | los 3 se activan solos; el neutro no activa ninguno |
| Swap re-skineado | 0,14 % de píxeles distintos (sin salto) |
| Cadencia | correr 0 frames repetidos (en uno); caminar en dos |
| Escena: patinaje · moving hold · acentos | 1e-13 px · 0 ventanas quietas · 110/144 = acentos |
| Escena: hash del frame 160 ×2 | idéntico |
| Escena: silueta | 1 mancha en sorpresa (Tadeo al 64 % del alto) y en desplome |
| Render | 0,15 s/frame a 1080×1920 |
| Tests | 242 passed, 1 xfailed |

**Límites:** el giro perfil → frente es un cambio de dibujo (con breakdown de
cabeza), no un giro 3D; en perfil la cara no cambia de expresión; en el frame
del giro aparecen guantes fantasma (las manos cambian de sitio de golpe).

**Estado: PARADA B.** Fabian aprueba la escena completa frente al piloto v2.

### Fase C — cine (PARADA C)

Aprobada la Fase B por Fabian (3 dic 2026, «Aprobado, sigue a C»).
Composición `KxRig3Cine` (200 f, 1080×1920 a sangre): la escena completa de la
Fase B, ahora dentro de un mundo, con cámara, acabado y sonido.

**Mundo por capas** (`kx_mundo.py` → `assets/kx_sets/rig3/`): ComfyUI local +
FLUX.1-schnell Q4 GGUF, gratis. **Licencias verificadas antes de producir**
(API de Hugging Face, 4 dic 2026): FLUX.1-schnell apache-2.0 · su GGUF
apache-2.0 · codificadores T5 apache-2.0 · `ae.safetensors` del repo schnell
apache-2.0 · CLIP-L de OpenAI MIT. Tres capas con **semilla fija**: fondo
(cocina, placa a sangre), medio (mueble con tostadora, recorte con alfa) y
frente (planta, recorte con alfa). Se generan UNA vez y se commitean: el render
no genera nada (determinismo). Pasadas a la recta INK→PAPER (B/N estricto). La
franja de arriba del fondo se descarta (traía un reloj repetido).

**Cámara 2.5D** (`rig3/camara3.js`): push-in lento ×1 → ×1,08 (inOutSine)
anclado cerca del suelo para que los pies no salgan; parallax por capa (fondo
0,35 · medio 0,7 · Tadeo 1 · planta 1,45) y la cámara acompaña el paso al 30 %
mientras camina; **micro-sacudida** sembrada que cae en ~6 frames en el pop del
número (f56), la recula (f110) y el desplome (f144). El número es pantalla: no
hace parallax.

**Acabado:** boil sembrado en dos también en las capas del fondo; perspectiva
atmosférica (el fondo con la línea en gris, el medio al 72 %, la planta en tinta
plena: Tadeo se despega del fondo sin color ni desenfoque); grano de película
sutil (`FilmGrain`, sembrado por frame); **motion blur dibujado**: 2 fantasmas
de mano en los golpes rápidos y de pie al caminar (velocidad en el mundo);
rojo solo en «$35» (2,5 % del cuadro; 0 % antes de que aparezca); Tadeo al 67 %
del alto en la sorpresa; la holgura número–Tadeo se mide CON la cámara (≥ 38 px
en los frames de la sorpresa; la caja del número bajó a 220 px de alto para eso).

**Sonido** (`rig3/eventos3.mjs` + `kx_rig3.py`): los eventos salen del propio
rig, no a mano: whoosh en el arranque de cada acción rápida (la mano cruza el
umbral del smear; ≥ 10 frames entre whooshes, nunca pisando un golpe, cada uno
con su tono sembrado para que no suene a tic) → f44 giro, f68 anticipación, f130
desplome; pop en el «$35» (f56); impacto en la recula (f110, medio) y en el
desplome (f144, pleno), que son los aterrizajes de pose sobre los acentos de la
voz. SFX sintetizados de la casa (`korex_motion.sfx`, sin licencias de
terceros), ducking contra la voz del narrador (attack 5 ms / release 200 ms),
limitador de bus y máster en dos pasadas: **−14,9 LUFS / −1,4 dBTP**.

| Medida (Fase C) | Resultado |
|---|---|
| Hash de píxel (frame 146 ×2) | idéntico |
| Rojo | 0 % sin número · 2,5 % con «$35» (≤ 8 %) |
| Holgura número–Tadeo con cámara | 255 / 97 / 38 / 104 / 117 px (f76/80/84/110/120) |
| Tadeo en la sorpresa | 67 % del alto |
| Sonido | whoosh 44/68/130 · pop 56 · impactos 110/144 = acentos |
| Máster | −14,9 LUFS integrados, −1,4 dBTP |
| Render | 0,16 s/frame a 1080×1920 |
| Tests | 250 passed, 1 xfailed |

Evidencia: `evidencia/rig3/fase_c/cine_rig3.mp4` (con sonido),
`cine_frames.png`, `lado_a_lado.png` (piloto F8 v2 · rig v2 · rig v3 B · cine).

**Límites:** el fondo es una placa plana (sin capas de profundidad dentro de la
propia cocina); la sacudida y el push son de cámara 2D por capas, no 3D;
whooshes y golpes son síntesis de la casa, sin foley grabado.

**Estado: PARADA C.** Aprobación final de Fabian. Sin merge.
