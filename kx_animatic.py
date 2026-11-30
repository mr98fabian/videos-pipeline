"""Fase 6 de la Misión 0001: modo animatic — render barato con el timing del final.

    py kx_montaje.py --animatic [--final output/<carpeta>/video.mp4]

Este módulo tiene las piezas; el comando vive en `kx_montaje.py` (mismo manifest,
misma composición `KxVideo`). Aquí:
  · `bundle()`: empaqueta `motion_graphics/src` una vez y lo reutiliza mientras el
    código no cambie (el empaquetado de webpack, ~8 s, se comía el presupuesto);
  · `render()`: `remotion render` a `--scale`, 1 de cada `NTH` frames (`--every-nth-frame`:
    la composición sigue a 30 fps, así el frame n del animatic es el frame n·NTH del final),
    con la prop `animatic` (sin grano), mudo;
  · `sync_audio()`: Δ por palabra de `words.json` por correlación cruzada de la voz;
  · `sync_imagen()`: Δ por palabra (franja del karaoke) y por corte contra el render final;
  · `sync_whisper()`: dato auxiliar (Whisper no decide: su propio error, mediana 108 ms
    en la Fase 1, es del orden del umbral de 120 ms).
Diseño y porqués: `misiones/0001-fase6-animatic.md` (Parte A).
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MG = ROOT / "motion_graphics"
BUNDLES = ROOT / "assets" / "cache" / "kx_bundle"  # ignorado por git
FPS = 30
SCALE = 0.25  # 1080×1920 → 270×480
CRF = 28
# 1 de cada 2 frames (15 fps, "en doses"): medido, el coste por frame de Remotion en esta
# máquina (~57 ms/frame/pestaña, igual con el manifest VACÍO) es el suelo; a 30 fps el
# animatic no baja de 16-18 s. Con NTH = 3 el peor caso del karaoke (33 ceil + 67 muestreo
# + 33 de alineación) pasaría de 120 ms: 2 es el único valor que cumple los dos criterios.
NTH = 2
DELTA_MAX_MS = 120.0
AUDIO_SR = 16000
AUDIO_BUSQUEDA_S = 0.25  # ± desfase buscado por palabra
IMG_VENTANA = 4  # ± frames alrededor de la entrada de cada palabra
IMG_K = 6  # desplazamientos probados: k ∈ [−6, 6]
CAPTION_BAND = (1240, 1480)  # y en 1080×1920 (kx_montaje.CAPTION_BAND)


# ---------- piezas puras (sin numpy: las prueba la CI) ----------

def manifest_sha1(m: dict) -> str:
    """Huella del manifest: la del animatic tiene que ser la del render final."""
    return hashlib.sha1(json.dumps(m, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def frame_de_entrada(start_s: float, fps: int = FPS) -> int:
    """Primer frame en que la palabra está activa en el karaoke: KxCaptions la marca
    cuando nowMs >= fromMs, y nowMs = frame/fps·1000 → frame = ceil(start·fps)."""
    return math.ceil(round(start_s * fps, 6))


def huella_src(mg: Path = MG) -> str:
    """Clave del bundle: el código de `src/` + package.json. Si algo cambia, se reempaqueta."""
    h = hashlib.sha1()
    files = sorted(p for p in (mg / "src").rglob("*") if p.is_file())
    for p in files + [mg / "package.json"]:
        h.update(str(p.relative_to(mg)).replace("\\", "/").encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def retraso_muestreo(f: int, nth: int = NTH) -> int:
    """Frames (a 30 fps) que tarda en verse en el animatic algo que empieza en el frame f del
    final: el animatic solo tiene los frames múltiplos de nth."""
    return -f % nth


def resumen(deltas_ms: list[float], max_ms: float = DELTA_MAX_MS) -> dict:
    """Δ absoluta por palabra → resumen y veredicto (todas ≤ max_ms)."""
    a = sorted(abs(d) for d in deltas_ms)
    if not a:
        return {"n": 0, "ok": False, "motivo": "sin medidas"}
    pct = lambda q: a[min(len(a) - 1, int(round(q * (len(a) - 1))))]
    return {"n": len(a), "mediana_ms": round(pct(0.5), 1), "p90_ms": round(pct(0.9), 1),
            "max_ms": round(a[-1], 1), "umbral_ms": max_ms, "fuera": sum(d > max_ms for d in a),
            "ok": a[-1] <= max_ms}


# ---------- render ----------

def bundle(log=print) -> tuple[Path, float]:
    """Devuelve (carpeta del bundle, segundos gastados en empaquetar: 0 si se reutiliza)."""
    dst = BUNDLES / huella_src()
    if (dst / "index.html").exists():
        return dst, 0.0
    dst.parent.mkdir(parents=True, exist_ok=True)
    t = time.time()
    subprocess.run(["npx", "remotion", "bundle", "src/index.jsx", f"--out-dir={dst}", "--log=error"],
                   cwd=MG, check=True, shell=True, timeout=600)
    log(f"bundle nuevo {dst.name}")
    return dst, round(time.time() - t, 1)


def render(serve: Path, props: Path, dst: Path, scale: float = SCALE, crf: int = CRF, nth: int = NTH) -> float:
    t = time.time()
    subprocess.run(["npx", "remotion", "render", str(serve), "KxVideo", str(dst), f"--props={props}",
                    f"--scale={scale}", f"--crf={crf}", "--image-format=jpeg", "--muted", "--log=error",
                    *([f"--every-nth-frame={nth}"] if nth > 1 else [])],
                   cwd=MG, check=True, shell=True, timeout=1800)
    return round(time.time() - t, 1)


def mux_voz(mudo: Path, voice: Path, dst: Path) -> float:
    """Voz sola (sin música, SFX ni máster: no mueven el timing y son lo caro de la Fase 5)."""
    t = time.time()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(voice), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dst)],
                   check=True, timeout=300)
    return round(time.time() - t, 1)


# ---------- medición ----------

def _pcm(path: Path, sr: int = AUDIO_SR):
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True, timeout=300).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def _xcorr_lag(ref, win, max_lag: int) -> tuple[int, float]:
    """Desfase (muestras) de `ref` dentro de `win` (win = ref con ±max_lag de margen),
    por correlación cruzada normalizada vía FFT. Devuelve (lag, correlación)."""
    import numpy as np

    n = len(win) + len(ref)
    nfft = 1 << (n - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(win, nfft) * np.conj(np.fft.rfft(ref, nfft)), nfft)[: len(win) - len(ref) + 1]
    cs = np.concatenate([[0.0], np.cumsum(win * win)])
    e = cs[len(ref):] - cs[: len(win) - len(ref) + 1]
    cn = c / (np.sqrt(np.maximum(e, 1e-12)) * math.sqrt(max(float(ref @ ref), 1e-12)))
    i = int(np.argmax(cn))
    return i - max_lag, float(cn[i])


def sync_audio(video: Path, voice: Path, words: list) -> dict:
    """Para cada palabra de words.json, su tramo de voice.wav se busca en la pista del
    vídeo a ±0,25 s. Δ = desfase hallado − 0 (la palabra debería estar donde dice words.json)."""
    a = _pcm(video)
    v = _pcm(voice)
    L = int(AUDIO_BUSQUEDA_S * AUDIO_SR)
    filas, deltas = [], []
    for s, e, w in words:
        i0, i1 = int(s * AUDIO_SR), int(e * AUDIO_SR)
        ref = v[i0:i1]
        if i1 - i0 < 160 or float(ref @ ref) < 1e-6:  # < 10 ms o silencio: no hay qué buscar
            filas.append({"palabra": w, "start": s, "omitida": "tramo vacío"})
            continue
        lo = max(0, i0 - L)
        win = a[lo:i1 + L]
        lag, r = _xcorr_lag(ref, win, i0 - lo)
        d = lag / AUDIO_SR * 1000
        deltas.append(d)
        filas.append({"palabra": w, "start": s, "delta_ms": round(d, 2), "corr": round(r, 3)})
    return {"metodo": f"correlación cruzada voice.wav↔pista del MP4, {AUDIO_SR} Hz, ±{AUDIO_BUSQUEDA_S} s",
            **resumen(deltas), "corr_min": round(min((f["corr"] for f in filas if "corr" in f), default=0), 3),
            "palabras": filas}


def _gris(video: Path, w: int, h: int, crop: tuple[int, int] | None = None):
    """Todos los frames en gris a w×h (y recorte de filas opcional) → array (n, filas, w)."""
    import numpy as np

    vf = f"scale={w}:{h}:flags=area,format=gray"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", vf, "-f", "rawvideo", "-"],
                         capture_output=True, check=True, timeout=900).stdout
    f = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.float32)
    return f[:, crop[0]:crop[1], :] if crop else f


def _alinear(A, F, f0: int, nth: int = NTH) -> tuple[int, float, float, float]:
    """A = animatic (frame j = instante j·nth del final), F = final a 30 fps. Devuelve el k
    (frames de 30 fps) que hace casar A[j] con F[j·nth + k] en una ventana que cruza f0,
    su coste, el margen sobre el segundo (< 0 = empate a 0,01 resuelto por |k| menor) y el
    contraste (peor − mejor coste: ~0 = la ventana no cambia y no hay nada que alinear)."""
    V, K = IMG_VENTANA, IMG_K
    c0 = round(f0 / nth)
    costes = {}
    for k in range(-K, K + 1):
        js = [j for j in range(c0 - V // nth - 1, c0 + V // nth + 2) if 0 <= j < len(A) and 0 <= j * nth + k < len(F)]
        if len(js) >= 3:  # en los bordes del vídeo solo cuentan los k que caben
            costes[k] = float(sum(abs(A[j] - F[j * nth + k]).mean() for j in js) / len(js))
    if len(costes) < 2:
        return 0, float("nan"), float("nan"), float("nan")
    orden = sorted(costes, key=lambda k: (round(costes[k], 2), abs(k)))
    return orden[0], costes[orden[0]], costes[orden[1]] - costes[orden[0]], max(costes.values()) - costes[orden[0]]


def sync_imagen(animatic: Path, final: Path, words: list, scenes: list[dict], nth: int = NTH) -> dict:
    """Δ por palabra de lo que se VE en el animatic contra words.json, en tres sumandos:
      ceil  — el karaoke del final enciende la palabra en ceil(start·30) (≤ 33 ms);
      muestreo — el animatic solo tiene 1 de cada nth frames (≤ (nth−1)·33 ms);
      k — desfase medido del animatic contra el final (franja del karaoke, ventana que cruza
          el cambio de palabra). El final respeta words.json por construcción (Fase 4).
    Cortes: lo mismo con el frame entero en el inicio de cada escena."""
    ms = 1000 / FPS
    w, h = round(1080 * SCALE), round(1920 * SCALE)
    band = (round(CAPTION_BAND[0] * SCALE), round(CAPTION_BAND[1] * SCALE))
    A, F = _gris(animatic, w, h, band), _gris(final, w, h, band)
    filas, deltas = [], []
    for s, _e, wd in words:
        f0 = frame_de_entrada(s)
        k, c, mg, ct = _alinear(A, F, f0, nth)
        if math.isnan(c):
            filas.append({"palabra": wd, "frame": f0, "omitida": "borde del vídeo"})
            continue
        d = (f0 - s * FPS) * ms + retraso_muestreo(f0, nth) * ms + abs(k) * ms
        deltas.append(d)
        filas.append({"palabra": wd, "start": s, "frame": f0, "k": k, "delta_ms": round(d, 1),
                      "coste": round(c, 3), "margen": round(mg, 3), "contraste": round(ct, 3)})
    A2, F2 = _gris(animatic, w // 2, h // 2), _gris(final, w // 2, h // 2)
    cortes, dc = [], []
    for sc in scenes[1:]:
        f0 = sc["from"]
        k, c, mg, ct = _alinear(A2, F2, f0, nth)
        if not math.isnan(c):
            d = retraso_muestreo(f0, nth) * ms + abs(k) * ms
            dc.append(d)
            cortes.append({"escena": sc["i"], "kind": sc["kind"], "frame": f0, "k": k, "delta_ms": round(d, 1), "margen": round(mg, 3), "contraste": round(ct, 3)})
    ks = [f["k"] for f in filas if "k" in f] + [c["k"] for c in cortes]
    return {"metodo": f"alineación animatic (1/{nth} frames) ↔ final ({w}×{h}, gris), ventana ±{IMG_VENTANA} frames, k∈[−{IMG_K},{IMG_K}]",
            "frames": {"animatic": int(len(A)), "final": int(len(F)), "nth": nth},
            "k_histograma": {str(k): ks.count(k) for k in sorted(set(ks))},
            "karaoke": {**resumen(deltas), "contraste_min": round(min((f["contraste"] for f in filas if "contraste" in f), default=0), 3),
                        "contraste_mediana": round(sorted(f["contraste"] for f in filas if "contraste" in f)[len(deltas) // 2], 3) if deltas else 0,
                        "palabras": filas},
            "cortes": {**resumen(dc), "escenas": cortes}}


def control_negativo(video: Path, final: Path, voice: Path, words: list, scenes: list[dict], out: Path) -> dict:
    """La medición tiene que FALLAR si el animatic está desfasado: copia con la voz retrasada
    200 ms y la imagen adelantada 2 frames del animatic (4 del final, 133 ms). Si alguna de
    las dos pasara, la medición no vale."""
    mal = out / "animatic_control_desfasado.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf", "trim=start_frame=2,setpts=PTS-STARTPTS",
                    "-af", "adelay=200:all=1", "-c:v", "libx264", "-crf", str(CRF), "-c:a", "aac", str(mal)],
                   check=True, timeout=300)
    a = sync_audio(mal, voice, words)
    i = sync_imagen(mal, final, words, scenes)
    r = {"inyectado": {"audio_ms": 200, "imagen_frames_30fps": 2 * NTH},
         "audio": {k: a[k] for k in ("mediana_ms", "max_ms", "fuera", "ok")},
         "karaoke": {k: i["karaoke"][k] for k in ("mediana_ms", "max_ms", "fuera", "ok")},
         "cortes": {k: i["cortes"][k] for k in ("max_ms", "fuera", "ok")}}
    r["detecta"] = not (a["ok"] or i["karaoke"]["ok"] or i["cortes"]["ok"])
    return r


def sync_whisper(video: Path, words: list, model_size: str = "small") -> dict:
    """Auxiliar, no decide: cobertura de palabras y Δ de inicio según Whisper."""
    import difflib

    from kx_captions import from_whisper
    from kx_gate import _norm

    heard = from_whisper(video, model_size)
    rn = [_norm(w) for _s, _e, w in words]
    hn = [_norm(c["text"]) for c in heard]
    sm = difflib.SequenceMatcher(a=rn, b=hn, autojunk=False)
    d = [heard[b.b + k]["startMs"] - words[b.a + k][0] * 1000 for b in sm.get_matching_blocks() for k in range(b.size)]
    return {"modelo": f"faster-whisper {model_size}", "cobertura": round(len(d) / max(len(rn), 1), 4),
            **{k: v for k, v in resumen(d).items() if k != "ok"}, "decide": False}
