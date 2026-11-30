# Guion piloto a 58 s y pizarra con palabras cortas

Rama `docs/guion-piloto-58s`. Solo texto: no se renderizó, sintetizó ni subió nada, y no se tocó código. El guion **espera aprobación de Fabian en el chat antes de producir** (regla 1 de la casa). Decisión C5 de `STYLE.md`: largo oficial 58 s, ~165–185 palabras (Fabian, 2026-11-29).

## Velocidad de `qw_korex`

Medida sobre `words.json` del piloto (`output/2026-11-21-el-banco-no-te-bloque-la-compra-por-erro/`, 176 palabras):

| Medida | Palabras/s |
|---|---|
| Cifra de Fabian | 2,97 |
| Medida con pausas incluidas: 176 / 58,59 s | **3,00** |
| Medida solo habla (sin los ~10,0 s de pausas entre frases): 176 / 48,59 s | **3,62** |

La cifra de Fabian es correcta para el ritmo de reloj (difiere un 1 %). Para convertir posiciones de palabra en tiempo se usa 2,97 p/s, que ya incluye las pausas.

## Guion

- Palabras: **172** (antes 176). Duración estimada: 172 / 2,97 = **57,9 s** (con 3,00 p/s: 57,3 s).
- Oraciones: 13, y los 13 `search_terms` y `character_terms` siguen 1:1; un solo beat `*` (escena 6, `*bruja/malvada`); índices de `motion.scenes` intactos.
- Giro: `twist_phrase` «Las reordenan de mayor a menor» cae en la palabra 67 de 172 = **39,0 %** (antes 38,1 %); banda 25–75 %.
- ñ: se conserva «pequeño» (Qwen3-TTS la pronuncia bien); no hay trampas sin ñ.
- Cambios: sentido intacto. «ni dudó» en la trampa (da aire entre «bloqueó» y «aprobó» para que la mano escriba); fuera «primero», «simplemente», «tú mismo», «grandes ya» (-6 palabras, +2 de «ni dudó» = -4 netos).

### Texto completo (tal como se leerá)

Traes cinco dólares en la cuenta, y compras un café de seis. El banco te lo deja pasar. Y ahí está la trampa: no te lo bloqueó, ni dudó, te lo aprobó a propósito. Ese pequeño arrastre te acaba de costar treinta y cinco dólares de sobregiro. Y si ese día hiciste varias compras chiquitas, muchos bancos no las cobran en el orden en que las hiciste. Las reordenan de mayor a menor, para que la cuenta se vacíe más rápido y caigas en sobregiro varias veces, no solo una. A eso se le llama sobregiro de cortesía, y por ley tienes que haber dicho que sí. Si nunca lo aceptaste, no deberían cobrártelo. La mayoría de los bancos tienen la opción de apagarlo: se llama declinar automáticamente. Con eso activado, la tarjeta se rechaza si no hay fondos. Eso sí, revisa qué pagos automáticos tienes activos, porque esos pueden rebotar. La próxima vez que veas sobregiro en tu estado de cuenta, no es mala suerte. Es un botón que nunca apagaste.

## Pizarra: ms por letra disponibles

Ventana = tiempo desde la palabra hablada que nombra el elemento hasta la palabra del siguiente elemento de pizarra (así lo resuelve `cue_ms` en `kx_pizarra.py`: nada se dibuja antes de ser nombrado). Glifos = caracteres que traza la mano. «Antes» se da con los tiempos reales del `words.json` (y entre paréntesis con el modelo 2,97 p/s); «después» con el modelo 2,97 p/s (el audio nuevo aún no existe).

| Elemento | Antes | ms/letra antes | Después | ms/letra después |
|---|---|---|---|---|
| mito (cue «bloqueó» → «aprobó») | BLOQUEADO (9) | **113** (112) | BLOQUEO (7), con «ni dudó» entre medias: 5 palabras = 1,68 s | **241** |
| verdad (cue «propósito» → «arrastre») | APROBADO (8) | 215 (126) | OK (2), 3 palabras = 1,01 s | 505 |
| arrastre (cue «arrastre» → «treinta») | -$1 (3) | 427 (561) | -$1 (3), sin cambio | 561 |
| cargo (cue «treinta» → «dólares») | +$35 (4) | **135** (252) | +$35 (4), sin cambio de texto | 252 (modelo); el real fue 135 |
| total (cue «sobregiro» → «varias») | =-$36 (5) | 496 (404) | =-$36 (5) | 404 |
| veces (cue «varias» → «compras») | ×3 (2) | **120** (168) | ×3 (2), sin elemento siguiente | sin tope |
| compras (cue «compras») | COMPRAS (7) | sin ventana medible | se propone **eliminarla** | n/a |

Lectura honesta: tres filas quedan bajo ~200 ms/letra con los tiempos reales del piloto (mito 113, cargo 135, veces 120). El cambio de guion arregla mito (113 → 241) y verdad. **Cargo** solo mejora si la voz real se parece al modelo 2,97 (252); el piloto dijo «treinta y cinco dólares» en 0,54 s, es decir, a ritmo de habla rápida, y ahí hay 135 ms/letra. Lo seguro para cargo es mover el cue de la raya de subrayado de «dólares» a «sobregiro» (ver propuesta), con lo que la ventana de «+$35» pasa a ~1,7 s = ~420 ms/letra. Falta confirmarlo con el audio nuevo.

> **Corrección (29 nov 2026, auditoría de Mijo, C1):** en esta tabla y en la propuesta de abajo el cargo aparece como «+$35». Es un error de signo: la cuenta del guion es $5 − $6 = −$1 y −$1 − $35 = −$36, así que el cargo se escribe **«-$35»**. Ya está corregido en el `SPEC` de `kx_pizarra.py`. El guion aprobado (172 palabras) no cambia; las filas 38, 43 y 53 se dejan como estaban para que la auditoría sea trazable.

## Propuesta de cambio en `SPEC` de `kx_pizarra.py` (NO aplicada)

Cambiar el `SPEC` es código y esta misión es solo documentación; queda como propuesta para la siguiente tanda de código:

```python
{"id": "mito",   "kind": "text", "text": "BLOQUEO", "cue": ["bloqueo", 1], ...},   # era BLOQUEADO
{"id": "tache",  "kind": "x", "ref": "mito", "cue": ["aprobo", 1], ...},             # sin cambio
{"id": "verdad", "kind": "text", "text": "OK", "cue": ["proposito", 1], ...},        # era APROBADO
# subraya: cue ["dolares", 1] -> ["sobregiro", 1]  (da ~420 ms/letra a "+$35")
# total "=-$36": cue ["sobregiro", 1] -> una palabra posterior de la misma oración (p. ej. "varias"), o dejarla si se prefiere el solape
# veces "×3": sin cambio
# compras: eliminar el elemento (la escena 4 ya lo dice con el concept «varias compras chiquitas»)
```

Además, `T0, T1 = 6.0, 18.0` (tramo de prueba) y los `cue` se deben revalidar: «ni dudó» desplaza ~0,7 s las palabras posteriores a la trampa. Los textos de pizarra no están embebidos en el JSON del guion (viven en `SPEC`), así que no hubo nada que cambiar en el JSON salvo el texto del guion. «OK» se elige porque «APROBÓ» (6) lleva tilde y no consta que el trazo de `trazo.mjs` la soporte; es un punto a validar.

## Verify

`py scripts/verify.py --ci --base origin/master`: ver el cuerpo del PR.
