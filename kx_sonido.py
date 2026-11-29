"""Fase 5 de la Misión 0001: la cadena de sonido de KoreX.

    py kx_sonido.py [scripts/<guion>.json] [carpeta_con_voz] [--tramo A B] [--out DIR]

Manifest de `kx_montaje.build_manifest` + voz `qw_korex` + guion → audio final con
FFmpeg (un solo grafo):

    voz ─┬────────────────────────────────────────────────────────────┐
         ├─ sidechain ► música (0,06, fades), atk 50 ms / rel 300 ms ──┤
         └─ sidechain ► bus SFX (×0,4),       atk 5 ms  / rel 200 ms ──┤► amix ► loudnorm (2 pasadas)

SFX SOLO en los beats del guion (nunca en cada corte):
  · giro   — escenas con `*` en `character_terms`: riser que termina 0,15 s antes del
             frame de inicio de la escena + impact en ese frame;
  · héroe  — `motion.hero.scene`: la cifra termina su count-up `HERO_COUNT` frames
             después del inicio (ver `Heroe` en plantillas/Plantillas.jsx): riser
             0,15 s antes + pop en el frame de aterrizaje.
Máster −14 LUFS integrados / −1,0 dBTP: la pasada 1 mide, la 2 aplica con measured_*;
el número del reporte se mide DESPUÉS, sobre el archivo final (incluye el AAC).
Reutiliza de `korex_motion.py` la síntesis numpy (`sfx`, caché assets/cache/kx_sfx),
`_resolve_music` y `_sound_report`.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
FPS = 30
SR = 48000
# duración de cada SFX (s) de korex_motion._synth; un test la contrasta con len(sfx()) si hay numpy.
# Se declara aquí para que beats() no necesite numpy (la CI solo instala pytest).
SFX_DUR = {"riser": 0.6, "impact": 0.7, "pop": 0.14, "whoosh": 0.38}
HERO_COUNT = 18          # frames de count-up de Heroe (Plantillas.jsx: `const COUNT = 18`)
RISER_LEAD = 0.15        # el riser TERMINA tantos s antes del momento (SOUND_DESIGN §2: 0,1-0,3)
GAIN = {"riser": 0.4, "impact": 0.2, "pop": 0.6}
MUSIC_VOL = 0.06
SFX_BUS_VOL = 1.0
TARGET_LUFS, TARGET_TP, TARGET_LRA = -14.0, -1.0, 11.0
MASTER_TOL_LUFS = 1.0


def _log(msg: str) -> None:
    print(f"[kx_sonido] {msg}", flush=True)


def _run(cmd: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} falló ({r.returncode}):\n{r.stderr[-2000:]}")
    return r


# ---------------------------------------------------------------------------
# Beats: de dónde sale cada SFX
# ---------------------------------------------------------------------------
def beats(data: dict, manifest: dict) -> list[dict]:
    """Beats del guion con sus cues, en segundos del VÍDEO COMPLETO.

    [{beat, scene, momento, cues: [{sfx, rol, t, fin, gain}]}]. Solo ellos hacen sonar un SFX.
    """
    import kx_cast

    scenes = manifest["scenes"]
    fps = manifest.get("fps", FPS)
    terms = data.get("character_terms") or []
    out: list[dict] = []

    def make(beat: str, i: int, momento: float, golpe: str) -> dict:
        rl, gl = SFX_DUR["riser"], SFX_DUR[golpe]
        t_r = momento - RISER_LEAD - rl
        return {"beat": beat, "scene": i, "momento": round(momento, 4), "cues": [
            {"sfx": "riser", "rol": "anticipo", "t": round(t_r, 4), "fin": round(t_r + rl, 4), "gain": GAIN["riser"]},
            {"sfx": golpe, "rol": "golpe", "t": round(momento, 4), "fin": round(momento + gl, 4), "gain": GAIN[golpe]},
        ]}

    for i, s in enumerate(scenes):
        if i < len(terms) and kx_cast.is_beat(terms[i]):
            out.append(make("giro", i, s["from"] / fps, "impact"))
    hero = (data.get("motion") or {}).get("hero", {}).get("scene")
    if hero is not None and hero < len(scenes):
        out.append(make("heroe", hero, (scenes[hero]["from"] + HERO_COUNT) / fps, "pop"))
    return sorted(out, key=lambda b: b["momento"])


def beats_en_tramo(bs: list[dict], t0: float, t1: float) -> list[dict]:
    """Beats cuyo momento cae dentro del tramo [t0, t1); tiempos relativos al tramo."""
    res = []
    for b in bs:
        if t0 <= b["momento"] < t1:
            res.append({**b, "momento": round(b["momento"] - t0, 4),
                        "cues": [{**c, "t": round(c["t"] - t0, 4), "fin": round(c["fin"] - t0, 4)} for c in b["cues"]]})
    return res


# ---------------------------------------------------------------------------
# Bus de SFX
# ---------------------------------------------------------------------------
def build_sfx_bus(bs_tramo: list[dict], dur: float, path: Path) -> None:
    import numpy as np

    import korex_motion as km

    bus = np.zeros(int(dur * SR) + SR, dtype=np.float32)
    for b in bs_tramo:
        for c in b["cues"]:
            x = km.sfx(c["sfx"]) * c["gain"]
            i = int(round(c["t"] * SR))
            if i < 0:
                x, i = x[-i:], 0
            j = min(len(bus), i + len(x))
            bus[i:j] += x[: j - i]
    km._write_wav(path, bus[: int(dur * SR)])


def resolve_music(data: dict) -> Path | None:
    """`korex_motion._resolve_music` + respaldo: el worktree no trae assets/music (ignorado
    por git) y vive en el repo principal (<repo>/.claude/worktrees/<w> → <repo>)."""
    import korex_motion as km

    try:
        p = km._resolve_music(data)
        if p and Path(p).exists():
            return Path(p)
    except Exception as e:  # noqa: BLE001 — se intenta el respaldo, no se oculta
        _log(f"_resolve_music falló ({e}); busco en el repo principal")
    m = data.get("music")
    if m is False or data.get("music_mood") is None:
        return None
    for base in (ROOT, *ROOT.parents[:3]):
        d = base / "assets" / "music"
        mf = d / "manifest.json"
        if not mf.exists():
            continue
        man = json.loads(mf.read_text(encoding="utf-8"))
        if isinstance(m, str) and (d / m).exists():
            return d / m
        por_era = sorted(d / k for k, v in man.items()
                         if isinstance(v, dict) and isinstance(m, str) and m in (v.get("era") or []) and (d / k).exists())
        if por_era:
            return por_era[0]
    return None


# ---------------------------------------------------------------------------
# Grafo FFmpeg
# ---------------------------------------------------------------------------
def _graph(t0: float, t1: float, music: bool, loudnorm: str, sinks: bool = False) -> str:
    dur = t1 - t0
    fade = min(2.5, dur / 4)
    st = "aformat=sample_rates=48000:channel_layouts=stereo"
    fc = (
        f"[0:a]atrim=start={t0:.4f}:end={t1:.4f},asetpts=PTS-STARTPTS,{st},asplit=4[v][vt1][vt2][vst];"
        f"[1:a]volume={SFX_BUS_VOL},{st}[s0];"
        # el bus de SFX también se agacha bajo la voz (más corto que la música: los acentos se oyen entre palabras)
        "[s0][vt1]sidechaincompress=threshold=0.03:ratio=4:attack=5:release=200,asplit=2[s][sst];"
    )
    labels = "[v][s]"
    if music:
        fc += (
            f"[2:a]loudnorm=I=-14:TP=-1.5:LRA=11,aloop=loop=-1:size=2e9,atrim=duration={dur:.4f},asetpts=PTS-STARTPTS,volume={MUSIC_VOL},"
            f"afade=t=in:st=0:d={fade:.2f},afade=t=out:st={max(dur - fade, 0):.2f}:d={fade:.2f},{st},asplit=2[mraw][m0];"
            "[m0][vt2]sidechaincompress=threshold=0.03:ratio=8:attack=50:release=300,asplit=2[m][mst];"
        )
        labels += "[m]"
    else:
        fc += "[vt2]anullsink;"
    n = labels.count("[")
    if sinks:  # pasada 2: los stems no se sacan, pero sus ramas no pueden quedar sueltas
        fc += "[vst]anullsink;[sst]anullsink;" + ("[mraw]anullsink;[mst]anullsink;" if music else "")
    fc += f"{labels}amix=inputs={n}:duration=first:dropout_transition=0:normalize=0,{loudnorm}[aout]"
    return fc


def _loudnorm(tp: float = TARGET_TP, measured: dict | None = None) -> str:
    base = f"loudnorm=I={TARGET_LUFS}:TP={tp}:LRA={TARGET_LRA}"
    if not measured:
        return base + ":print_format=json"
    return (base + f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:measured_LRA={measured['input_lra']}"
            f":measured_thresh={measured['input_thresh']}:offset={measured['target_offset']}:linear=true")


def _inputs(voice: Path, sfx_wav: Path, music: Path | None) -> list[str]:
    ins = ["-i", str(voice), "-i", str(sfx_wav)]
    return ins + (["-i", str(music)] if music else [])


def medir_archivo(path: Path) -> dict:
    """LUFS integrado y true peak del ARCHIVO (ebur128), no de la pasada del filtro."""
    r = _run(["ffmpeg", "-nostats", "-v", "info", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"\bI:\s+(-?[\d.]+) LUFS", tail)
    tp = re.search(r"True peak:.*?Peak:\s+(-?[\d.]+) dBFS", tail, re.S)
    lra = re.search(r"LRA:\s+(-?[\d.]+) LU", tail)
    if not (i and tp):
        raise RuntimeError(f"no pude leer ebur128 de {path}:\n{tail[-600:]}")
    return {"lufs_integrado": float(i.group(1)), "true_peak_dbtp": float(tp.group(1)),
            "lra": float(lra.group(1)) if lra else None}


def _read_wav(path: Path):
    import numpy as np

    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768


def medir_ducking(stems: dict[str, Path]) -> dict:
    """Ventanas de 100 ms. Con voz = RMS de la voz > −30 dBFS (0,03), sin voz = < −46 dBFS.
    · atenuacion: RMS(música cruda) − RMS(música con ducking), mediana en ventanas con voz.
    · música sin voz vs con voz: RMS de la música ya mezclada en cada tipo de ventana."""
    import numpy as np

    v, mr, md = (_read_wav(stems[k]) for k in ("voz", "musica_cruda", "musica_ducking"))
    n = min(len(v), len(mr), len(md))
    win = int(0.1 * SR)
    rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)  # noqa: E731
    db = lambda r: 20 * math.log10(r)  # noqa: E731
    att, con, sin = [], [], []
    for k in range(0, n - win, win):
        vr = rms(v[k:k + win])
        a, b = rms(mr[k:k + win]), rms(md[k:k + win])
        if vr > 0.03:
            att.append(db(a) - db(b))
            con.append(db(b))
        elif vr < 0.005:
            sin.append(db(b))
    med = lambda xs: round(float(np.median(xs)), 1) if xs else None  # noqa: E731
    return {
        "musica_cruda_rms_db": round(db(rms(mr)), 1),
        "ventanas_con_voz": len(att), "ventanas_sin_voz": len(sin),
        "atenuacion_db_mediana": med(att),
        "musica_con_voz_db": med(con), "musica_sin_voz_db": med(sin),
        "musica_sin_menos_con_db": round(med(sin) - med(con), 1) if con and sin else None,
        "params": {"threshold": 0.03, "ratio": 8, "attack_ms": 50, "release_ms": 300},
    }


# ---------------------------------------------------------------------------
# Mezcla
# ---------------------------------------------------------------------------
def mezclar(data: dict, manifest: dict, voice: Path, out_dir: Path, tramo: tuple[float, float] | None = None,
            words: list | None = None) -> dict:
    """Escribe `audio.m4a` (AAC 192k 48 kHz) y devuelve el reporte (sin medir el MP4 final:
    eso lo hace `medir_final` cuando ya hay un archivo con ese audio)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    total = manifest["durationInFrames"] / manifest.get("fps", FPS)
    t0, t1 = tramo if tramo else (0.0, total)
    if not (0 <= t0 < t1 <= total + 0.05):
        raise ValueError(f"tramo {t0}-{t1} fuera del vídeo (0-{total:.2f})")
    dur = t1 - t0
    bs_all = beats(data, manifest)
    bs = beats_en_tramo(bs_all, t0, t1)
    fuera = [b for b in bs_all if not (t0 <= b["momento"] < t1)]
    music = resolve_music(data)
    sfx_wav = out_dir / "sfx_bus.wav"
    build_sfx_bus(bs, dur, sfx_wav)
    ins = _inputs(voice, sfx_wav, music)
    stems = {k: out_dir / f"stem_{k}.wav" for k in ("voz", "musica_cruda", "musica_ducking", "sfx_ducking")}

    # pasada 1: mide (y vuelca los stems para el ducking)
    cmd1 = ["ffmpeg", "-y", "-nostats", *ins, "-filter_complex", _graph(t0, t1, bool(music), _loudnorm()),
            "-map", "[aout]", "-f", "null", "-",
            "-map", "[vst]", "-ac", "1", str(stems["voz"]), "-map", "[sst]", "-ac", "1", str(stems["sfx_ducking"])]
    if music:
        cmd1 += ["-map", "[mraw]", "-ac", "1", str(stems["musica_cruda"]), "-map", "[mst]", "-ac", "1", str(stems["musica_ducking"])]
    r1 = _run(cmd1)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r1.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm no devolvió su JSON de medida:\n" + r1.stderr[-1500:])
    pas1 = json.loads(m.group(0))

    # pasada 2: aplica con measured_*. El AAC puede subir el pico unas décimas: si pasa de
    # −1,0 dBTP se baja el techo lo que sobró y se repite (máx. 3 intentos).
    audio = out_dir / "audio.m4a"
    tp, final = TARGET_TP, {}
    for intento in range(3):
        _run(["ffmpeg", "-y", "-nostats", *ins, "-filter_complex", _graph(t0, t1, bool(music), _loudnorm(tp, pas1), sinks=True),
              "-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(audio)])
        final = medir_archivo(audio)
        if final["true_peak_dbtp"] <= TARGET_TP:
            break
        tp = round(tp - (final["true_peak_dbtp"] - TARGET_TP) - 0.1, 2)
        _log(f"true peak {final['true_peak_dbtp']} tras el AAC: bajo el techo a {tp} y repito")

    report = {
        "tramo": [t0, t1], "duracion_s": round(dur, 3),
        "musica": music.name if music else None,
        "cadena": {"musica_vol": MUSIC_VOL, "musica_base": "pista normalizada a -14 LUFS antes de aplicar musica_vol (así 0,06 no depende de lo fuerte que venga el mp3)", "sfx_bus_vol": SFX_BUS_VOL, "formato": "AAC 192k 48 kHz",
                   "ducking_musica": "sidechaincompress thr 0.03 ratio 8 atk 50 ms rel 300 ms",
                   "ducking_sfx": "sidechaincompress thr 0.03 ratio 4 atk 5 ms rel 200 ms",
                   "master": f"loudnorm 2 pasadas I={TARGET_LUFS} TP={TARGET_TP} LRA={TARGET_LRA}"},
        "master": {"objetivo_lufs": TARGET_LUFS, "objetivo_tp_dbtp": TARGET_TP, "tolerancia_lufs": MASTER_TOL_LUFS,
                   "pasada1": {k: pas1[k] for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")},
                   "techo_aplicado_dbtp": tp, "intentos": intento + 1,
                   "medido_en": "audio.m4a (ebur128)", **final},
        "ducking": medir_ducking(stems) if music else None,
        "beats": [{"beat": b["beat"], "escena": b["scene"], "momento_tramo_s": b["momento"],
                   "momento_video_s": round(b["momento"] + t0, 4)} for b in bs],
        "beats_fuera_del_tramo": [{"beat": b["beat"], "escena": b["scene"], "momento_video_s": b["momento"]} for b in fuera],
        "sfx": [{"sfx": c["sfx"], "rol": c["rol"], "beat": b["beat"], "escena": b["scene"],
                 "t_tramo_s": c["t"], "t_video_s": round(c["t"] + t0, 4), "fin_tramo_s": c["fin"],
                 "momento_tramo_s": b["momento"], "gain": c["gain"]} for b in bs for c in b["cues"]],
    }
    import korex_motion as km
    report["sfx_vs_voz"] = km._sound_report(stems["voz"], stems["sfx_ducking"])
    return report


def medir_final(video: Path, report: dict) -> dict:
    """Mide el MP4 (o m4a) final y sustituye el número del reporte por el del archivo entregado."""
    med = medir_archivo(video)
    report["master"].update(med)
    report["master"]["medido_en"] = video.name + " (ebur128)"
    lo, hi = TARGET_LUFS - MASTER_TOL_LUFS, TARGET_LUFS + MASTER_TOL_LUFS
    report["master"]["ok_lufs"] = lo <= med["lufs_integrado"] <= hi
    report["master"]["ok_true_peak"] = med["true_peak_dbtp"] <= TARGET_TP + 0.2
    return report


_UNI = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece",
        "catorce", "quince", "dieciseis", "diecisiete", "dieciocho", "diecinueve", "veinte"]
_DEC = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}


def num_es(n: int) -> list[str]:
    """0-99 en palabras (sin tildes): Whisper escribe «35» donde la voz dijo «treinta y cinco»."""
    if n <= 20:
        return [_UNI[n]]
    if n < 30:
        return ["veinti" + _UNI[n - 20]]
    d, u = divmod(n, 10)
    return [_DEC[d]] + (["y", _UNI[u]] if u else [])


def transcribir_y_comparar(video: Path, words: list, t0: float, t1: float, model_size: str = "small",
                           min_coincidencia: float = 0.90) -> dict:
    """Whisper sobre el MP4 RENDERIZADO (la mezcla final, con música y SFX), no sobre la voz
    bruta, contra las palabras de `words.json` que caen enteras dentro del tramo."""
    import difflib

    from kx_captions import from_whisper
    from kx_gate import _norm

    ref = [w for s, e, w in words if s >= t0 - 0.02 and e <= t1]  # solo palabras ENTERAS dentro del tramo
    rn = [_norm(w) for w in ref]
    vocab = set(rn)
    heard: list[str] = []
    for c in from_whisper(video, model_size):
        t = c["text"].strip()
        dig = re.sub(r"\D", "", t)
        if dig.isdigit() and len(dig) <= 2 and not re.search(r"[a-zA-Z]", t):
            heard.extend(num_es(int(dig)))
            continue
        if heard and _norm(heard[-1]) not in vocab and _norm(heard[-1] + t) in vocab:
            heard[-1] += t  # Whisper parte compuestos ("sobre giro"): se reúnen si así existen en el guion
        else:
            heard.append(t)
    hn = [_norm(h) for h in heard]
    sm = difflib.SequenceMatcher(a=rn, b=hn, autojunk=False)
    ok = {blk.a + k for blk in sm.get_matching_blocks() for k in range(blk.size)}
    frac = len(ok) / max(len(rn), 1)
    return {"modelo": f"faster-whisper {model_size}", "fuente": video.name, "tramo": [t0, t1],
            "referencia": " ".join(ref), "escuchado": " ".join(heard),
            "palabras_referencia": len(rn), "palabras_coinciden": len(ok), "coincidencia": round(frac, 4),
            "minimo": min_coincidencia, "ok": frac >= min_coincidencia,
            "no_escuchadas": [ref[i] for i in range(len(ref)) if i not in ok]}


def mux(video: Path, audio: Path, dst: Path) -> Path:
    """Sustituye la pista de audio del vídeo por la mezcla (el vídeo no se re-codifica)."""
    _run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
          "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", str(dst)])
    return dst


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("guion", nargs="?", default=None)
    ap.add_argument("src", nargs="?", default=None)
    ap.add_argument("--tramo", nargs=2, type=float, metavar=("A", "B"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    import kx_montaje as kmo

    guion = Path(a.guion) if a.guion else kmo.GUION
    src = Path(a.src) if a.src else kmo.PILOT
    data = json.loads(guion.read_text(encoding="utf-8"))
    words = json.loads((src / "words.json").read_text(encoding="utf-8"))
    voice = next(p for p in (src / "voice.wav", src / "voice.mp3") if p.exists())
    plan = kmo.PLAN_SOBREGIRO if guion.name == kmo.GUION.name else None
    m = kmo.build_manifest(data, words, "kxm/montaje/" + voice.name, plan)
    out = Path(a.out) if a.out else ROOT / "output" / "kx-sonido"
    rep = mezclar(data, m, voice, out, tuple(a.tramo) if a.tramo else None)
    rep = medir_final(out / "audio.m4a", rep)
    (out / "sound_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("master", "ducking", "beats")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
