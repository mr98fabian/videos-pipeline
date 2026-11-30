# Método de guiones Tonyshev

Método aprobado por Fabian el 2026-11-28; matriz de ángulos confirmada por Fabian el 2026-11-28.

## Regla previa: validar el tema antes de producir

Antes de producir, se valida el tema contra lo que ya funcionó en otros creadores. Herramientas del repo para eso:

- `vidiq_tools.py` (outliers: `py vidiq_tools.py radar-terms`).
- Antes de cualquier llamada a vidIQ, se revisa el saldo de créditos (regla 2 de `misiones/INSTRUCCIONES.md`).

## Mensaje 1: buscar problemas

> Dame 10 problemas del tema que preocupen a la gente, con una pregunta potente por cada uno.

## Mensaje 2: escribir el guion

Elegir la pregunta más potente y escribir un guion de 58 s (~165–185 palabras; el «30 s» original del método queda sustituido, ver abajo) con gancho en la primera frase, explicación sencilla y pregunta final para los comentarios.

## Sistema de ángulos

Cada sesgo o tema se trabaja en 7 videos: la misma temática con 7 ángulos distintos, uno por pecado capital. La columna de ángulo es una plantilla vacía que se rellena por tema.

| Pecado | Ángulo |
|---|---|
| Soberbia | |
| Avaricia | |
| Lujuria | |
| Ira | |
| Gula | |
| Envidia | |
| Pereza | |

## Reglas de la casa que siguen mandando

- El guion completo se aprueba en el chat antes de producir (`misiones/INSTRUCCIONES.md`, regla 1).

## Largo del guion (conflicto C5, resuelto)

**Resuelto el 2026-11-29 (decisión de Fabian, conflicto C5 de `STYLE.md`).** El largo oficial del guion es **58 s, ~165–185 palabras** (a 2,97 palabras/s con `qw_korex`). El «30 s» que citaba el método queda sustituido por este largo; el mínimo de 58 s de la regla 4 de `misiones/INSTRUCCIONES.md` (guarda de `youtube_api.upload_video`) ya no choca con el método. Medición y guion piloto en `misiones/guion-piloto-58s.md`.
