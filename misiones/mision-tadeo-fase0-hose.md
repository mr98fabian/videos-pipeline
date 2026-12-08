Modelo: Opus

MISIÓN: Tadeo Fase 0.1 — rig hose 2.5D en Blender (SOLO el rig y su checkpoint; nada de piloto todavía). Repo Videos, worktree Videos-fase0, rama feat/tadeo-fase0-hose desde master. Referencias obligatorias en misiones/referencias/: tadeo-frente-tpose-v2.png, tadeo-perfil-tpose-v2.png, tadeo-espalda-tpose-v2.png, tadeo-turnaround-v2.png.

LA BARRA DE FABIAN, EN SUS PALABRAS (congelada; no rediseñar):
- El diseño está APROBADO: «el diseño no es el problema, ese me gusta». Guantes blancos GRANDES, zapatos negros grandes, piernas delgadas, overol corto, antifaz negro, cola anillada gruesa. Copiarlo, no reinterpretarlo.
- Lo que juzga: fluidez, articulaciones que NO se lean cercenadas, nada «acartonado», poses claras en foto fija y en miniatura de teléfono.
- Sus tres defectos marcados: hombro, caminata en perfil, cola.
- Congelado también: blanco y negro estricto (rojo SOLO para deuda), Tadeo MUDO (D2: narra el narrador, Tadeo reacciona), callejón y luz ya aprobados («las luces se ven increíble»), 9:16 1080×1920, Tadeo al 60–80% del frame en reacciones.

POR QUÉ ESTA RUTA (investigación viral 2026-12-07, ~/workspace/research_notes/videos-virales-animados-claude-pipeline-20261207-2214/report.md en la VM de Mijo; resumen operativo aquí):
- Ningún canal viral de Shorts animados es Claude-solo; los grandes son equipos. La ruta solo creíble para un rubber-hose B/N es híbrido 2.5D: personaje 2D plano con extremidades-tubo sobre deformación continua, dentro de sets 3D Blender, expresiones por reemplazo.
- Causa raíz de los 3 fracasos: piezas rígidas que rotan sin deformarse → la articulación se lee amputada. Un tubo continuo que se curva no tiene nada que cercenar. Meshy queda SOLO para props (hucha, paraguas, monstruo-deuda), NO para el cuerpo de Tadeo. Moho Pro ($399.99 único) es plan B SOLO si este checkpoint falla en semana 2 y Fabian lo aprueba; esta noche no se compra nada.

TÉCNICA VERIFICADA A USAR (no improvisar otra):
1. Piezas por elemento físico: cabeza, torso/overol, cada brazo, cada pierna, cola, guantes, zapatos como objetos Grease Pencil o planos con la imagen del diseño aprobado (material emission, sin sombreado 3D sobre el personaje). Principio Ewilan: un objeto por elemento, parentado FK por transforms, SIN weight painting sobre dibujos (cada redibujo exigiría pesos nuevos; el rig nunca debe bloquear redibujar).
2. Brazos y piernas = tubos hose: curvas Bézier con tubo de radio constante o cadenas de bendy bones / spline IK (Rigify Rubber Tweak = 1, o CloudRig Limb: Generic rubber-hose si está disponible). Mano/pie = objeto hijo al final de la curva. El tubo se SOLAPA dentro del torso generosamente; nunca borde contra borde.
3. Cola = cadena de 6–7 huesos/curva con volumen constante y anillos del diseño; debe separarse visualmente de la pierna en perfil.
4. Squash & stretch con preservación de volumen (s / 1/s) disponible en torso y cabeza; timing on-twos (12 fps efectivos) para el clip de prueba.
5. Blender MCP en vivo obligatorio (puerto 9876, mcp-for-blender): verifica con la herramienta look que ves la escena real antes de construir; llamadas MCP SERIALIZADAS (socket único, nunca en paralelo); guarda el .blend antes de cada bloque de código. Sin ojos MCP no hay construcción.

CANDADOS DUROS (si uno no se cumple, paras y reportas; no sustituyas la ruta):
1. PROHIBIDO PIL. PROHIBIDO cuerpo procedural. PROHIBIDO primitivas bpy apiladas como héroe. PROHIBIDO Meshy para el cuerpo de Tadeo. Las piezas salen del diseño aprobado v2; si una pieza no se puede recortar limpia del diseño, paras y reportas qué pieza falta.
2. Tu auto-reporte NO aprueba nada. Mijo audita por lectura visual en 3 checkpoints y su veredicto manda. En cada checkpoint dejas evidencia en blender/tadeo-fase0/evidencia/ y PARAS a esperar el veredicto de Mijo. Una ronda de corrección por checkpoint con el defecto nombrado; segundo fallo en el mismo checkpoint = paras y reportas el bloqueo en claro con la alternativa (Moho semana 2). Nunca presentes como bueno algo que no pasó.
3. Presupuesto: $0 de dinero real. Sin compras, sin Meshy Pro, sin activos pagos. Presupuesto de esfuerzo de esta misión: rig v1 en una sesión; si CP2 falla dos veces, se para (no quemar la noche iterando).

CHECKPOINTS (los mide Mijo sobre tu evidencia, en movimiento cuando toca):
- CP1 PIEZAS: stills de cada pieza y del personaje montado (frente/perfil/espalda) junto al diseño aprobado. Pasa si: identidad P6 intacta (antifaz, guantes blancos grandes, zapatos negros, overol corto, cola anillada gruesa) y valores B/N verificados por píxeles (blancos >200, negros <40 en las piezas). Si la identidad no está, no se riggea.
- CP2 RIG (el checkpoint de la Fase 0): tira de flexión del brazo 0°→180° en pasos de 30°, paso largo de pierna, cola en curva S; cada pose renderizada a 1080×1920 Y a 360 px de ancho. Pasa si: a 360 px NO se ve separación del contorno ni fondo atravesando la articulación en flexión máxima (hueco medido = 0 px de fondo dentro de la silueta en la zona de la articulación), el hombro se lee continuo en las 7 poses, y la cola mantiene volumen separada de la pierna. Evidencia: tiras + medición numérica del hueco por pose.
- CP3 MOVIMIENTO (solo si CP2 pasa): clip de 3 s a 1080×1920: señalar (point) + encogerse (shrug) + 4 pasos en el sitio en perfil. Se juzga EN MOVIMIENTO, no en stills. Pasa si: sin lectura cercenada en ningún frame, pie en contacto con patinaje medido = 0 px durante el apoyo, poses extremas legibles en miniatura 270×480, y nada se lee «acartonado» (holds visibles, no interpolación lineal continua).

ALCANCE DE ESTA NOCHE (no te salgas): piezas + rig v1 + CP1/CP2 (+CP3 si CP2 pasa). NO expresiones nuevas (eso es Fase 0.2: ojos×6/bocas×6), NO sets nuevos, NO piloto, NO audio. El callejón aprobado se usa solo como fondo de las pruebas CP2/CP3.

ENTREGA: blender/tadeo-fase0/evidencia/ con stills por checkpoint, tiras de flexión con su versión 360 px, miniaturas 270×480, medición numérica (hueco en articulación, patinaje, valores B/N), clip CP3 si aplica, y REPORTE.md con bloqueos honestos y tiempo real. Commit + push de feat/tadeo-fase0-hose; NO fusiones; NO borres ramas. Todo resultado llega a Fabian solo tras la auditoría visual de Mijo, con los fallos dichos en claro.
