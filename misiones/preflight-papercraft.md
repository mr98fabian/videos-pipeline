# Preflight Papercraft — Tadeo (2026-12-07)

## Cómo lo hacen los que ya lo lograron
- Papercraft (skill xikhar/papercraft, MIT): láminas planas con grosor 1.5–3%, cruces ranuradas, cajas plegadas, luz lateral con sombras teñidas, lente macro tilt-shift, 100–250 piezas, movimiento por bisagras. Prueba: el mismo skill produjo dioramas válidos con 7 modelos distintos en 5–16 min/escena.
- mromidev/claude-animated-shorts: personaje paramétrico toon.ts (14 expresiones, walk plantado 0.8 m), short probado 67 s, look medido con verificador.
- Keep Warm: corto 100% código con auditoría numérica por frame (contacto 13 cm→1.8 mm, pies plantados).
- Rubber-hose por código: limbs Bézier sin codos ±20%, squash volumen s/1/s, on-twos tq=floor(t·12)/12.

## Anti-patrones (prohibidos)
- Personaje desde primitivas bpy a ciegas (4 sesiones fallaron Dec 6–7: segmentado, sin cola, walk ilegible).
- Piezas SVG separadas: al rotar exponen el fondo y cada path rasteriza su propio AA → lectura «cercenado». Solución: cuerpo continuo + tubos hose().
- Construir sin ver: toda pasada sin stills/contact sheet leídos por el constructor está prohibida.
- Keyframes de locomoción inventados sin auditoría: el walk se mide (pie apoyado no desliza).

## Técnica del héroe
- Cuerpo continuo plano con la textura del diseño aprobado de Tadeo.
- Brazos/piernas/cola: tubos hose() — curva gruesa tinta + fina color, sin codos; el rubber-hose no tiene articulaciones que cercenar.
- Librería de 12–16 expresiones/reacciones (swaps de cara), mirada que apunta, springs en cola/orejas.
- Walk plantado auditado numéricamente; bob 3–7%; on-twos 12 fps.
- Mundos: diorama de papel B/N en capas con parallax; luz compartida y sombra de contacto para integrar al héroe.

## Puerta P1–P7
P1 silueta papel legible · P2 articulaciones leen tubo/papel, no cercenadas · P3 cola presente con volumen · P4 walk legible en perfil sin patinaje · P5 miniatura 270×480 reconocible · P6 identidad = diseño aprobado · P7 costo/tiempo medido.

## Costos
$0 extra (solo suscripción Claude). Meshy Pro $20/mes queda como mejora si tras 3 rondas la expresión no se lee a thumbnail 270×480.
