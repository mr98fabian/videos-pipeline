"""Lógica pura del gate Día 0 (Fase 7): umbrales y veredictos, SIN numpy, ffmpeg ni Whisper.

Vive aparte de `kx_gate.py` para que los tests de la CI (que solo instala pytest) puedan
importarla. Cada umbral cita su fuente; los que son decisión propia lo dicen.
"""
from __future__ import annotations

import difflib
import re
import unicodedata

# --- 1. Duración -------------------------------------------------------------------------
# misiones/INSTRUCCIONES.md regla 4 y youtube_api.upload_video(min_duration=58.0)
DURACION_MIN_S = 58.0

# --- 2. Sincronía con el TTS (Whisper sobre el MP4) ---------------------------------------
# misiones/0001-fase5-sonido.md criterio 2 y kx_sonido.transcribir_y_comparar(min_coincidencia=0.90)
COBERTURA_MIN = 0.90
# misiones/evidencia/0001-fase1/gate.json → whisper.word_drift_ms_median = 108 ms; margen ×1,4.
# DECISIÓN PROPIA: la cifra de la Fase 1 es el error de alineación del propio Whisper.
DERIVA_MEDIANA_MAX_MS = 150.0
# misiones/evidencia/0001-fase1/gate.json → whisper.word_drift_ms_p90 = 160 ms; margen ×1,5
# (la Fase 6 midió un máximo de 208 ms: misiones/evidencia/0001-fase6/sync.json → whisper).
# DECISIÓN PROPIA de margen.
DERIVA_P90_MAX_MS = 250.0

# --- 4. Movimiento -----------------------------------------------------------------------
# STYLE.md §6 «nada estático más de 5 s»
ESTATICO_MAX_S = 5.0
# DECISIÓN PROPIA, medida en el piloto de la Fase 5: el grano da 0,34-0,50 de media |Δ| (0-255)
# a 135×240 con promedio de área; el menor movimiento real observado es ≥ 0,8.
ESTATICO_EPS = 0.8
MOV_FPS = 2.0  # muestras por segundo
MOV_W, MOV_H = 135, 240

# --- 6. Sonido ---------------------------------------------------------------------------
# kx_sonido.TARGET_LUFS = -14.0, MASTER_TOL_LUFS = 1.0 (STYLE §8)
LUFS_OBJETIVO, LUFS_TOL = -14.0, 1.0
# kx_sonido.TARGET_TP = -1.0 y la tolerancia de kx_sonido.medir_final (+0,2)
TRUE_PEAK_MAX = -1.0 + 0.2
AUDIO_DUR_TOL_S = 0.5  # DECISIÓN PROPIA: una pista que no dura lo que el vídeo es un mux roto

# --- 7. Hoja de poses --------------------------------------------------------------------
# misiones/0001-fase2-rig-tadeo.md: las cinco láminas aprobadas
POSES_APROBADAS = ["decidido", "confundido", "orgulloso", "explicando", "asombro"]


def norm(w: str) -> str:
    """Minúsculas, sin tildes, solo [a-z0-9$] (igual que el `_norm` de Fase 1)."""
    w = unicodedata.normalize("NFKD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9$]", "", w)


def check_duracion(dur_s: float, tramo: bool = False) -> tuple[list[str], dict]:
    info = {"segundos": round(dur_s, 3), "minimo": DURACION_MIN_S, "relajado_por_tramo": tramo}
    if tramo or dur_s >= DURACION_MIN_S:
        return [], info
    return [f"duración {dur_s:.1f} s < {DURACION_MIN_S:.0f} s (regla 4: mínimo por Short)"], info


def palabras_oidas(caps: list[dict], vocab: set[str]) -> list[dict]:
    """Saca de las captions de Whisper una lista de palabras comparable con el guion:
    «35» → «treinta y cinco» y los compuestos que Whisper parte («sobre giro») se reúnen si así
    existen en la referencia. Cada elemento: {"text", "startMs"}."""
    from kx_sonido import num_es

    out: list[dict] = []
    for c in caps:
        t = c["text"].strip()
        dig = re.sub(r"\D", "", t)
        if dig.isdigit() and len(dig) <= 2 and not re.search(r"[a-zA-Z]", t):
            for k, w in enumerate(num_es(int(dig))):
                out.append({"text": w, "startMs": c["startMs"] if k == 0 else c["endMs"]})
            continue
        if out and norm(out[-1]["text"]) not in vocab and norm(out[-1]["text"] + t) in vocab:
            out[-1] = {**out[-1], "text": out[-1]["text"] + t}
        else:
            out.append({"text": t, "startMs": c["startMs"]})
    return out


def sincronia(ref: list[tuple[str, float | None]], heard: list[dict]) -> dict:
    """ref: [(palabra, inicio_s | None)]; heard: salida de `palabras_oidas`.
    → cobertura y, si hay tiempos, derivas |inicio oído − inicio TTS| en ms por palabra emparejada."""
    rn = [norm(w) for w, _ in ref]
    hn = [norm(h["text"]) for h in heard]
    sm = difflib.SequenceMatcher(a=rn, b=hn, autojunk=False)
    pares = [(blk.a + k, blk.b + k) for blk in sm.get_matching_blocks() for k in range(blk.size)]
    derivas = [abs(heard[j]["startMs"] - ref[i][1] * 1000) for i, j in pares if ref[i][1] is not None]
    firmadas = [heard[j]["startMs"] - ref[i][1] * 1000 for i, j in pares if ref[i][1] is not None]
    return {"palabras_referencia": len(rn), "palabras_coinciden": len(pares),
            "cobertura": round(len(pares) / max(len(rn), 1), 4),
            "derivas_ms": derivas, "sesgo_ms": (sorted(firmadas)[len(firmadas) // 2] if firmadas else None),
            "no_escuchadas": [ref[i][0] for i in range(len(rn)) if i not in {p[0] for p in pares}]}


def _percentil(xs: list[float], q: float) -> float:
    s = sorted(xs)
    k = (len(s) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def check_sincronia(s: dict) -> tuple[list[str], dict]:
    fails: list[str] = []
    d = s["derivas_ms"]
    info = {"cobertura": s["cobertura"], "palabras_referencia": s["palabras_referencia"],
            "palabras_coinciden": s["palabras_coinciden"], "minimo_cobertura": COBERTURA_MIN,
            "no_escuchadas": s["no_escuchadas"][:20]}
    if s["cobertura"] < COBERTURA_MIN:
        fails.append(f"Whisper solo oye {s['cobertura']:.1%} de las palabras (< {COBERTURA_MIN:.0%}): "
                     f"{s['palabras_coinciden']}/{s['palabras_referencia']}")
    if d:
        med, p90 = _percentil(d, 0.5), _percentil(d, 0.9)
        info.update(deriva_ms_mediana=round(med), deriva_ms_p90=round(p90), deriva_ms_max=round(max(d)),
                    sesgo_ms=round(s["sesgo_ms"]), maximo_mediana=DERIVA_MEDIANA_MAX_MS, maximo_p90=DERIVA_P90_MAX_MS)
        if med > DERIVA_MEDIANA_MAX_MS:
            fails.append(f"voz fuera de sincronía con el TTS: deriva mediana {med:.0f} ms > "
                         f"{DERIVA_MEDIANA_MAX_MS:.0f} ms (sesgo {s['sesgo_ms']:+.0f} ms)")
        if p90 > DERIVA_P90_MAX_MS:
            fails.append(f"voz fuera de sincronía con el TTS: deriva p90 {p90:.0f} ms > {DERIVA_P90_MAX_MS:.0f} ms")
    else:
        info["deriva"] = "no medida (sin words.json solo hay texto)"
    return fails, info


def rachas_estaticas(muestras, dist, eps: float = ESTATICO_EPS, dt: float = 1.0 / MOV_FPS) -> list[tuple[float, float]]:
    """Recorre `muestras` (una cada `dt` s) con un ancla: la racha continúa mientras
    dist(ancla, muestra) < eps; al superarla, esa muestra es el ancla nueva.
    → [(t_inicio, duración_s)] de TODAS las rachas (el llamador filtra por duración)."""
    out: list[tuple[float, float]] = []
    ancla = None
    t0 = 0.0
    last_i = -1
    for i, m in enumerate(muestras):
        if ancla is None:
            ancla, t0 = m, i * dt
        elif dist(ancla, m) >= eps:
            out.append((t0, (i - 1) * dt - t0 + dt))
            ancla, t0 = m, i * dt
        last_i = i
    if ancla is not None:
        out.append((t0, last_i * dt - t0 + dt))
    return out


def check_movimiento(rachas: list[tuple[float, float]], max_s: float = ESTATICO_MAX_S) -> tuple[list[str], dict]:
    largas = [(round(t, 1), round(d, 1)) for t, d in rachas if d > max_s]
    info = {"racha_max_s": round(max((d for _, d in rachas), default=0.0), 1), "maximo_s": max_s,
            "eps": ESTATICO_EPS, "rachas_largas": [{"desde_s": t, "dura_s": d} for t, d in largas]}
    fails = [f"imagen estática {d:.1f} s (> {max_s:.0f} s) desde t={t:.1f}s (fuera del karaoke)" for t, d in largas]
    return fails, info


def check_sonido(tiene_audio: bool, dur_audio: float | None, dur_video: float, lufs: float | None,
                 tp: float | None, cobertura: float, animatic: bool = False) -> tuple[list[str], dict]:
    info = {"tiene_audio": tiene_audio, "relajado_por_animatic": animatic,
            "objetivo_lufs": LUFS_OBJETIVO, "tolerancia_lufs": LUFS_TOL, "true_peak_max": TRUE_PEAK_MAX}
    if not tiene_audio:
        return ["sin pista de audio"], info
    fails: list[str] = []
    info.update(duracion_audio_s=round(dur_audio or 0, 3), lufs_integrado=lufs, true_peak_dbtp=tp)
    if dur_audio is not None and abs(dur_audio - dur_video) > AUDIO_DUR_TOL_S:
        fails.append(f"el audio dura {dur_audio:.1f} s y el vídeo {dur_video:.1f} s (mux roto)")
    if cobertura < COBERTURA_MIN:
        fails.append(f"voz ausente o ininteligible: Whisper oye {cobertura:.1%} (< {COBERTURA_MIN:.0%})")
    if animatic:
        return fails, info
    if lufs is None or abs(lufs - LUFS_OBJETIVO) > LUFS_TOL:
        fails.append(f"LUFS integrado {lufs} fuera de {LUFS_OBJETIVO:.0f} ± {LUFS_TOL:.0f}")
    if tp is not None and tp > TRUE_PEAK_MAX:
        fails.append(f"true peak {tp:.1f} dBTP > {TRUE_PEAK_MAX:.1f} dBTP")
    return fails, info


# --- 7. Contraste del karaoke (corrección C2 de la auditoría del 29 nov) -------------------
# Un cuadro con karaoke se lee si se ve TODA su página, no «algo»: en el Giro (karaoke INK
# sobre tarjeta INK) la palabra activa seguía viéndose dentro de su chip y el resto no.
# Un píxel de la franja (y 1240-1480) es «texto» si se aparta ≥ CONTRASTE_DELTA (0-255) del
# tono de fondo de su entorno (PAPER o INK según la media de una ventana de
# 2·CONTRASTE_RADIO+1 px): INK sobre PAPER se aparta 223, una palabra pendiente (opacidad
# 0,32) ~71, INK sobre INK 0. Se compara con lo que ocupa la página: sus letras × PX_LETRA.
# MEDIDO en el piloto v1 (YtjRZoczjj0, 1.784 cuadros con karaoke): fuera del Giro la mediana
# es 1.804 px de texto por letra (p5 1.281); dentro del Giro, máx. 997.
# DECISIÓN PROPIA: se lee si ve ≥ LEGIBLE_MIN (60 %) de lo esperado → umbral 1.082 px/letra.
CONTRASTE_DELTA = 60
CONTRASTE_RADIO = 30
PX_LETRA = 1804.0
LEGIBLE_MIN = 0.60


def _rachas(cuadros: list[int]) -> list[tuple[int, int]]:
    out: list[list[int]] = []
    for f in cuadros:
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return [(a, b) for a, b in out]


def legible(px_texto: float, letras: int) -> float:
    """Fracción del texto de la página que se ve (1,0 = lo que ocupa normalmente)."""
    return px_texto / (letras * PX_LETRA) if letras else 1.0


def check_contraste(muestras: list[tuple[int, float, int]], fps: float) -> tuple[list[str], dict]:
    """muestras: [(cuadro, píxeles de texto en la franja, letras de la página)] de los cuadros
    con karaoke. Falla con el segundo y los cuadros de cada racha ilegible."""
    vis = {f: legible(px, n) for f, px, n in muestras}
    malos = sorted(f for f, v in vis.items() if v < LEGIBLE_MIN)
    fallos = [f"karaoke ilegible en {a / fps:.2f}-{(b + 1) / fps:.2f} s (cuadros {a}-{b}): franja y texto del mismo "
              f"tono, se ve el {min(vis[f] for f in range(a, b + 1)):.0%} de la página (mín. {LEGIBLE_MIN:.0%})"
              for a, b in _rachas(malos)]
    peor = min(vis, key=vis.get) if vis else None
    return fallos, {"cuadros": len(muestras), "cuadros_ilegibles": len(malos), "legible_min": LEGIBLE_MIN,
                    "px_letra": PX_LETRA, "delta": CONTRASTE_DELTA,
                    "peor": {"cuadro": peor, "t": round(peor / fps, 3), "visible": round(vis[peor], 3)} if vis else None}


# --- 8. Continuidad del marcador (corrección C3) -------------------------------------------
# El tope por cuadro lo da el motor (trazo.mjs MARKER.maxPxFrame: el viaje legítimo más
# rápido). DECISIÓN PROPIA: aparecer o desaparecer solo se permite casi transparente
# (opacidad ≤ MARCADOR_POP_MAX_A); si no, es un teletransporte aunque no recorra distancia.
MARCADOR_POP_MAX_A = 0.35


def check_marcador(pistas: list[list[tuple[int, dict | None]]], fps: float, max_px: float) -> tuple[list[str], dict]:
    """pistas: una por escena de pizarra, [(cuadro, {x, y, a} | None)] consecutivos."""
    fallos: list[str] = []
    peor = 0.0
    for pista in pistas:
        for (f0, m0), (f1, m1) in zip(pista, pista[1:]):
            if f1 != f0 + 1:
                continue
            t = f"{f1 / fps:.2f} s (cuadro {f0}→{f1})"
            if m0 and m1:
                d = ((m1["x"] - m0["x"]) ** 2 + (m1["y"] - m0["y"]) ** 2) ** 0.5
                peor = max(peor, d)
                if d > max_px:
                    fallos.append(f"marcador salta {d:.0f} px en {t}; puede viajar {max_px:.0f} px por cuadro")
            elif m1 and m1.get("a", 1) > MARCADOR_POP_MAX_A:
                fallos.append(f"marcador aparece de golpe en {t} (opacidad {m1.get('a', 1):.2f})")
            elif m0 and m0.get("a", 1) > MARCADOR_POP_MAX_A:
                fallos.append(f"marcador desaparece de golpe en {t} (opacidad {m0.get('a', 1):.2f})")
    return fallos, {"escenas": len(pistas), "max_px_cuadro": max_px, "peor_salto_px": round(peor, 1),
                    "pop_max_a": MARCADOR_POP_MAX_A}


def veredicto(resultados: dict[str, list[str]]) -> tuple[int, list[str]]:
    """{check: [motivos]} → (exit code, líneas «[check] motivo»)."""
    lineas = [f"[{k}] {m}" for k, ms in resultados.items() for m in ms]
    return (1 if lineas else 0), lineas


def ruta_pose(pose: str, carpeta) -> "object | None":
    """`<pose>.png`; si no existe, la primera variante `<pose>_1.png`."""
    for nombre in (f"{pose}.png", f"{pose}_1.png"):
        p = carpeta / nombre
        if p.exists():
            return p
    return None
