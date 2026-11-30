"""Fase 4 de la Misión 0001: plantillas y montaje — la ruta nueva de KoreX.

    py kx_montaje.py [scripts/<guion>.json] [carpeta_con_voz] [--out DIR] [--evid DIR]

Guion JSON + `words.json` de `qw_korex` → manifest → `npx remotion render KxVideo`
(solo Remotion: ni Flow ni Wan) → gate de la Fase 1 sobre el MP4:
  · paleta y rojo ≤8 % por frame;
  · zona segura: nada oscuro fuera de la caja;
  · sin color en la caja de Tadeo + 24 px, con la caja DE CADA ESCENA (tadeoBox()
    vía layout.js), no una caja fija para todo el vídeo;
  · bucle: el último frame es el frame 0 (stills sin pérdida, fuera del karaoke);
  · las 6 plantillas y el CTA aparecen.
Audio (Fase 5): `kx_sonido.py` — voz + música con ducking + SFX solo en los beats + máster
−14 LUFS; el MP4 final lleva esa pista (el render de Remotion sale mudo). `--tramo A B`
renderiza solo ese tramo. Sustituye a `korex_motion.py` → KorexMotion (LEGACY, de referencia).
Animatic (Fase 6): `--animatic` — el mismo manifest a 270×480, sin grano, con la voz sola, y la
sincronía por palabra medida (`kx_animatic.py`). `--con-final` renderiza también el final de
referencia con el mismo bundle y el mismo reloj; `--final MP4` compara contra uno ya hecho.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
MG = ROOT / "motion_graphics"
KX = MG / "src" / "kx"
PILOT = ROOT / "output" / "2026-11-29-kx-piloto-sobregiro"  # voz del guion aprobado (Fase 8)
GUION = ROOT / "scripts" / "korex-sobregiro-cortesia.json"
EVID = ROOT / "misiones" / "evidencia" / "0001-fase4"
EVID_ANIMATIC = ROOT / "misiones" / "evidencia" / "0001-fase6"
FPS = 30
SEED = 20261129
PLANTILLAS = ("hook", "tadeo", "pizarra", "heroe", "giro", "cierre")
LOOP_MAX_DIFF = 2.0  # media de |Δ| (0-255) entre frame 0 y el último, fuera del karaoke: solo el grano
CAPTION_BAND = (1240, 1480)

# Plan de escenas del sobregiro (una por oración). La regla general está en
# plan_auto(); este plan la fija para el piloto porque el guion actual se
# escribió para el prototipo (bruja, conceptos blueprint) y se reescribe en la
# Fase 8. Las tablas de pizarra salen de kx_pizarra.SPEC (Fase 3, segundos 6-18).
PLAN_SOBREGIRO = [
    {"kind": "hook", "pose": "confundido"},
    {"kind": "tadeo", "pose": "orgulloso"},
    {"kind": "pizarra", "board": 0},
    {"kind": "heroe"},
    {"kind": "pizarra", "board": 0},
    {"kind": "giro"},
    {"kind": "tadeo", "pose": "explicando"},
    {"kind": "tadeo", "pose": "confundido"},
    {"kind": "pizarra", "board": 1},
    {"kind": "tadeo", "pose": "decidido"},
    {"kind": "tadeo", "pose": "explicando"},
    {"kind": "tadeo", "pose": "decidido"},
    {"kind": "cierre", "pose": "orgulloso"},
]
# Tablero 1: el gesto de la casa otra vez (mito → X → verdad) sobre la escena 8.
BOARD_1 = [
    # 29 nov (revisión cuadro por cuadro): con SOBREGIRO en «apagarlo» y la X en «llama» la
    # mano iba a ×13 y ×18 (la X tenía 120 ms antes de DECLINAR) y el marcador volaba 600
    # px por cuadro. SOBREGIRO entra al abrir la escena («mayoría») y se tacha en «apagarlo».
    # Bajado 60 px: el chip «SIGUE A TADEO» (CTA, desde el 70 %) tocaba SOBREGIRO.
    {"id": "mito2", "kind": "text", "text": "SOBREGIRO", "cue": ["mayoria", 1], "x": 120, "y": 480, "cap": 84, "ink": "ink", "idea": 0},
    {"id": "tache2", "kind": "x", "ref": "mito2", "cue": ["apagarlo", 1], "ink": "debt", "idea": 0},
    {"id": "verdad2", "kind": "text", "text": "DECLINAR", "cue": ["declinar", 1], "x": 120, "y": 660, "cap": 84, "ink": "ink", "idea": 0},
]
TRANS = {"heroe": "flash", "giro": "flash"}  # el resto, barrido de tinta


def _log(msg: str) -> None:
    print(f"[kx_montaje] {msg}", flush=True)


def layout_eval(code: str, timeout: int = 120):
    """Ejecuta ESM con acceso a kx/tokens.js, kx/tadeo/ y kx/plantillas/layout.js
    (node puro, sin npm: lo usan el driver y los tests de CI)."""
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        shutil.copytree(KX / "tadeo", t / "kx" / "tadeo")
        (t / "kx" / "plantillas").mkdir(parents=True)
        shutil.copy2(KX / "plantillas" / "layout.js", t / "kx" / "plantillas" / "layout.js")
        shutil.copy2(KX / "tokens.js", t / "kx" / "tokens.js")
        (t / "package.json").write_text('{"type":"module"}', encoding="utf-8")
        (t / "run.js").write_text(code, encoding="utf-8")
        r = subprocess.run(["node", str(t / "run.js")], capture_output=True, text=True, encoding="utf-8", timeout=timeout)
        if r.returncode != 0:
            raise RuntimeError(f"node falló:\n{r.stderr}")
        return json.loads(r.stdout)


def layout() -> dict:
    return layout_eval('import { layoutJSON } from "./kx/plantillas/layout.js";'
                       "process.stdout.write(JSON.stringify(layoutJSON()));")


def plan_auto(data: dict, n: int) -> list[dict]:
    """Regla general: 0 hook, última cierre, la del héroe, la del beat giro;
    `tadeo/<pose>` → tadeo; el resto pizarra (tablero único)."""
    import kx_cast

    terms = data.get("character_terms") or [""] * n
    hero = (data.get("motion") or {}).get("hero", {}).get("scene")
    plan = []
    for i in range(n):
        t = terms[i] if i < len(terms) else ""
        pose = kx_cast.strip_beat(t).split("/")[-1] if t.lstrip("*").startswith("tadeo/") else None
        if i == 0:
            plan.append({"kind": "hook", "pose": pose or "confundido"})
        elif i == n - 1:
            plan.append({"kind": "cierre", "pose": pose or "orgulloso"})
        elif i == hero:
            plan.append({"kind": "heroe"})
        elif kx_cast.is_beat(t):
            plan.append({"kind": "giro"})
        elif pose:
            plan.append({"kind": "tadeo", "pose": pose})
        else:
            plan.append({"kind": "pizarra", "board": 0})
    return plan


def resolve_board(spec: list[dict], words: list, t0: float, t1: float) -> list[dict]:
    import kx_pizarra as kp

    sl = kp.words_slice(words, t0, t1)
    out = [{**el, "startMs": kp.cue_ms(sl, el["cue"]) + round(t0 * 1000)} for el in spec]
    last = max(out, key=lambda e: e["startMs"])
    last["untilMs"] = round(t1 * 1000)  # el último acaba antes del corte de su escena
    return out


def build_manifest(data: dict, words: list, voice_rel: str, plan: list[dict] | None = None) -> dict:
    import korex_motion as km
    import kx_captions
    import kx_pizarra as kp

    sentences = km.split_sentences(data["script"])
    starts = km.sentence_starts([tuple(w) for w in words], sentences)
    n = len(sentences)
    plan = plan or plan_auto(data, n)
    if len(plan) != n:
        raise ValueError(f"plan de {len(plan)} escenas para {n} oraciones")
    dur_s = words[-1][1]
    total = math.ceil(dur_s * FPS)
    froms = [round(s * FPS) for s in starts] + [total]
    scenes, prev_pose = [], None
    for i, p in enumerate(plan):
        s = {"i": i, "kind": p["kind"], "from": froms[i], "dur": froms[i + 1] - froms[i], "text": sentences[i]}
        if p["kind"] in ("hook", "tadeo", "cierre"):
            s["pose"] = p["pose"]
            if p["kind"] == "tadeo":
                s["desde"] = prev_pose
                s["beat"] = bool(p.get("beat"))
            prev_pose = p["pose"]
        if p["kind"] == "pizarra":
            s["board"] = p["board"]
        if p["kind"] == "heroe":
            s["hero"] = dict((data.get("motion") or {}).get("hero") or km.detect_hero(sentences[i]) or {"text": "?"})
            s["hero"].setdefault("label", "")
            s["hero"].setdefault("label_top", "")
        if p["kind"] == "giro":
            s["text"] = data.get("twist_phrase") or sentences[i]
        if i:
            s["trans"] = TRANS.get(p["kind"], "barrido")
        scenes.append(s)
    # tableros: el 0 cubre las escenas de pizarra del tramo 6-18 s (Fase 3);
    # el 1 la escena 8 del sobregiro. Cada uno se resuelve en su ventana.
    boards = []
    used = sorted({s["board"] for s in scenes if s["kind"] == "pizarra"})
    for b in used:
        if b == 0:
            malos = kp.check_cuenta(kp.SPEC, " ".join(w[2] for w in words))
            if malos:  # la matemática de la pizarra se comprueba antes de renderizar
                raise ValueError("; ".join(malos))
            boards.append({"seed": SEED, "elements": resolve_board(kp.SPEC, words, kp.T0, kp.T1)})
        else:
            sc = [s for s in scenes if s.get("board") == b]
            t0, t1 = sc[0]["from"] / FPS, (sc[-1]["from"] + sc[-1]["dur"]) / FPS
            boards.append({"seed": SEED + b, "elements": resolve_board(BOARD_1, words, t0, t1)})
    cta_from, cta_to = round(total * 0.7), round(total * 0.9)
    hook_scene = scenes[0]
    return {
        "fps": FPS, "durationInFrames": total, "voice": voice_rel,
        "hook": {"text": data.get("hook_card") or sentences[0], "pose": hook_scene["pose"]},
        "scenes": scenes, "boards": boards,
        "cta": {"from": cta_from, "dur": cta_to - cta_from, "text": "SIGUE A TADEO"},
        "captions": kx_captions.from_tts(words),
    }


def char_boxes_at(manifest: dict, lay: dict) -> list[tuple[int, int, list[dict]]]:
    """[(frame_desde, frame_hasta, cajas)] — la caja de Tadeo + 24 px de cada escena
    (con y sin beat, unión de la pose de entrada y la de llegada)."""
    out = []
    for s in manifest["scenes"]:
        sitio = {"hook": "hook", "tadeo": "tadeo", "cierre": "cierre", "heroe": "heroe"}.get(s["kind"])
        if not sitio:
            out.append((s["from"], s["from"] + s["dur"], []))
            continue
        poses = {"heroe": ["asombro"], "cierre": [s.get("pose"), manifest["hook"]["pose"]]}.get(s["kind"], [s.get("pose"), s.get("desde")])
        boxes = []
        for p in {p for p in poses if p}:
            boxes += lay["cajas"][sitio][p]
        out.append((s["from"], s["from"] + s["dur"], boxes))
    return out


def check_palette_escenas(video: Path, manifest: dict, lay: dict, fps: float = 6, t_off: float = 0.0) -> tuple[list[str], dict]:
    import kx_gate

    spans = char_boxes_at(manifest, lay)
    worst_off = worst_debt = 0.0
    worst_t, cpx, carea, frames = 0.0, 0, 0, 0
    for t, img in kx_gate._frames(video, fps):
        f = round((t + t_off) * FPS)  # t_off: el tramo renderizado empieza en t_off s del vídeo
        boxes = next((b for a, z, b in spans if a <= f < z), [])
        # un corte pone la escena vecina: se excluyen los ±6 frames de cada corte
        near_cut = any(abs(f - a) <= 6 for a, _, _ in spans[1:])
        off, debt, c, a = kx_gate._palette_frame(img, [] if near_cut else boxes, 2, kx_gate.OFF_TOL)
        if off > worst_off:
            worst_off, worst_t = off, t
        worst_debt = max(worst_debt, debt)
        cpx, carea, frames = cpx + c, carea + a, frames + 1
    frac = cpx / max(carea, 1)
    return (kx_gate._palette_verdict(worst_off, worst_debt, frac, f" (peor frame t={worst_t:.1f}s)"),
            {"frames": frames, "off_palette_max": round(worst_off, 6), "debt_max": round(worst_debt, 4),
             "char_color_fraction": round(frac, 6), "char_box_area_px": carea})


def still(props: Path, frame: int, dst: Path) -> Path:
    subprocess.run(["npx", "remotion", "still", "src/index.jsx", "KxVideo", str(dst), f"--props={props}",
                    f"--frame={frame}", "--log=error"], cwd=MG, check=True, shell=True, timeout=900)
    return dst


def check_loop(first: Path, last: Path) -> tuple[list[str], dict]:
    import numpy as np
    from PIL import Image

    a = np.asarray(Image.open(first).convert("RGB")).astype(float)
    b = np.asarray(Image.open(last).convert("RGB")).astype(float)
    mask = np.ones(a.shape[:2], bool)
    mask[CAPTION_BAND[0]:CAPTION_BAND[1], :] = False
    d = float(np.abs(a - b)[mask].mean())
    fails = [] if d <= LOOP_MAX_DIFF else [f"bucle: el último frame difiere del frame 0 ({d:.2f} > {LOOP_MAX_DIFF})"]
    return fails, {"mean_abs_diff": round(d, 3), "max": LOOP_MAX_DIFF, "excluye_franja_karaoke": list(CAPTION_BAND)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("guion", nargs="?", default=str(GUION))
    ap.add_argument("src", nargs="?", default=str(PILOT))
    ap.add_argument("--out", default=None)
    ap.add_argument("--evid", default=str(EVID))
    ap.add_argument("--tramo", nargs=2, type=float, metavar=("A", "B"),
                    help="renderiza solo el tramo A-B s (frames de remotion + audio recortado igual)")
    ap.add_argument("--animatic", action="store_true", help="animatic 270×480 con la voz + sincronía medida (Fase 6)")
    ap.add_argument("--con-final", action="store_true", help="con --animatic: renderiza también el final de referencia")
    ap.add_argument("--final", default=None, help="con --animatic: MP4 final ya renderizado para comparar la imagen")
    ap.add_argument("--whisper", action="store_true", help="con --animatic: Whisper como dato auxiliar (no decide)")
    ap.add_argument("--control", action="store_true", help="con --animatic y final: control negativo (desfase inyectado debe fallar)")
    a = ap.parse_args()
    import kx_gate
    import kx_sonido

    data = json.loads(Path(a.guion).read_text(encoding="utf-8"))
    src = Path(a.src)
    voice = next(p for p in (src / "voice.wav", src / "voice.mp3") if p.exists())
    words = json.loads((src / "words.json").read_text(encoding="utf-8"))
    out = Path(a.out).resolve() if a.out else ROOT / "output" / f"{dt.date.today():%Y-%m-%d}-kx-montaje"
    evid = Path(a.evid).resolve()
    out.mkdir(parents=True, exist_ok=True)
    evid.mkdir(parents=True, exist_ok=True)
    pub = MG / "public" / "kxm" / "montaje"  # ignorado por git
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copy2(voice, pub / voice.name)

    plan = PLAN_SOBREGIRO if Path(a.guion).name == GUION.name else None
    m = build_manifest(data, words, f"kxm/montaje/{voice.name}", plan)
    if a.animatic:
        return animatic(a, m, words, voice)
    props = evid / "props.json"
    props.write_text(json.dumps({"manifest": m}, ensure_ascii=False, indent=1), encoding="utf-8")
    lay = layout()
    (evid / "layout.json").write_text(json.dumps(lay, ensure_ascii=False, indent=1), encoding="utf-8")

    video = out / "video.mp4"
    mudo = out / "video_mudo.mp4"
    tramo = tuple(a.tramo) if a.tramo else None
    frames = ([f"--frames={round(tramo[0] * FPS)}-{round(tramo[1] * FPS) - 1}"] if tramo else [])
    _log(f"render {m['durationInFrames']} frames{f' (tramo {tramo[0]}-{tramo[1]} s)' if tramo else ''} → {video}")
    import time
    t = time.time()
    subprocess.run(["npx", "remotion", "render", "src/index.jsx", "KxVideo", str(mudo), f"--props={props}",
                    "--crf=18", "--muted", "--log=error", *frames], cwd=MG, check=True, shell=True, timeout=3600)
    render_s = round(time.time() - t, 1)
    import kx_animatic
    (out / "manifest.sha1").write_text(kx_animatic.manifest_sha1(m), encoding="utf-8")  # para comparar con el animatic
    # Fase 5: el audio lo hace kx_sonido (voz + música con ducking + SFX en los beats + máster
    # −14 LUFS); se sustituye la pista sin re-codificar el vídeo.
    snd = kx_sonido.mezclar(data, m, voice, out / "sonido", tramo)
    kx_sonido.mux(mudo, out / "sonido" / "audio.m4a", video)
    snd = kx_sonido.medir_final(video, snd)
    kx_gate.save_report(evid / "sound_report.json", snd)
    t0, t1 = tramo or (0.0, m["durationInFrames"] / FPS)
    tr = kx_sonido.transcribir_y_comparar(video, words, t0, t1)
    kx_gate.save_report(evid / "transcripcion.json", tr)

    report: dict = {"render_s": render_s, "frames": m["durationInFrames"], "duracion_s": round(m["durationInFrames"] / FPS, 2)}
    fails: list[str] = []
    if not snd["master"]["ok_lufs"]:
        fails.append(f"máster: {snd['master']['lufs_integrado']} LUFS fuera de −14 ± 1")
    if not snd["master"]["ok_true_peak"]:
        fails.append(f"máster: true peak {snd['master']['true_peak_dbtp']} dBTP > −1,0 (+0,2)")
    if not tr["ok"]:
        fails.append(f"Whisper sobre el MP4: {tr['coincidencia']:.0%} < {tr['minimo']:.0%}")
    report["sonido"] = {"lufs": snd["master"]["lufs_integrado"], "true_peak_dbtp": snd["master"]["true_peak_dbtp"],
                        "ducking_db": (snd["ducking"] or {}).get("atenuacion_db_mediana"),
                        "sfx": len(snd["sfx"]), "whisper": tr["coincidencia"]}
    if tramo:
        # el tramo no contiene las 6 plantillas ni el bucle: solo lo que se puede medir en él
        report["tramo"] = list(tramo)
        for name, fn in (("palette", lambda: check_palette_escenas(video, m, lay, t_off=tramo[0])),
                         ("safe_zone", lambda: kx_gate.check_safe_zone(video, manifest=m))):
            f, info = fn()
            fails += f
            report[name] = info
        report["fails"] = fails
        kx_gate.contact_sheet(video, evid / "contactsheet.png")
        kx_gate.save_report(evid / "gate.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=1))
        print("OK" if not fails else "FALLA")
        return 1 if fails else 0
    kinds = [s["kind"] for s in m["scenes"]]
    report["plantillas"] = {k: [s["i"] for s in m["scenes"] if s["kind"] == k] for k in PLANTILLAS}
    report["cta"] = m["cta"]
    report["transiciones"] = {s["i"]: s.get("trans") for s in m["scenes"][1:]}
    missing = [k for k in PLANTILLAS if k not in kinds] + ([] if m.get("cta") else ["cta"])
    if missing:
        fails.append(f"faltan plantillas: {missing}")

    f0 = still(props, 0, out / "frame_0000.png")
    fl = still(props, m["durationInFrames"] - 1, out / "frame_last.png")
    f, info = check_loop(f0, fl)
    fails += f
    report["bucle"] = info
    # un still por plantilla en su punto asentado (hoja de plantillas)
    sheet = []
    for k in PLANTILLAS:
        s = next(s for s in m["scenes"] if s["kind"] == k)
        # el punto asentado: lejos de los cortes (la transición tapa el borde)
        if k in ("tadeo", "pizarra"):
            s = max((x for x in m["scenes"] if x["kind"] == k), key=lambda x: x["dur"])
        fr = s["from"] + (s["dur"] - 2 if k == "cierre" else s["dur"] - 12 if k == "pizarra" else min(s["dur"] // 2, 45))
        sheet.append(still(props, fr, out / f"plantilla_{k}.png"))
    cs = m["cta"]["from"] + 20
    sheet.append(still(props, cs, out / "plantilla_cta.png"))
    for name, fn in (("palette_still", lambda: kx_gate.check_palette_image(sheet[3], [])),
                     ("palette", lambda: check_palette_escenas(video, m, lay)),
                     ("safe_zone", lambda: kx_gate.check_safe_zone(video, manifest=m))):
        f, info = fn()
        fails += f
        report[name] = info
    report["fails"] = fails
    import kx_pizarra as kp
    kp.strip(sheet, evid / "plantillas.png", thumb_w=300)
    kx_gate.contact_sheet(video, evid / "contactsheet.png")
    kx_gate.save_report(evid / "gate.json", report)
    print(json.dumps({k: v for k, v in report.items() if k != "transiciones"}, ensure_ascii=False, indent=1))
    print("OK" if not fails else "FALLA")
    return 1 if fails else 0


def animatic(a, m: dict, words: list, voice: Path) -> int:
    """Fase 6: el mismo manifest, la misma composición; barato y con el timing del final."""
    import kx_animatic as ka
    import kx_gate

    out = Path(a.out).resolve() if a.out else ROOT / "output" / f"{dt.date.today():%Y-%m-%d}-kx-animatic"
    evid = Path(a.evid).resolve() if a.evid != str(EVID) else EVID_ANIMATIC
    out.mkdir(parents=True, exist_ok=True)
    evid.mkdir(parents=True, exist_ok=True)
    sha = ka.manifest_sha1(m)
    props = out / "props_animatic.json"
    props.write_text(json.dumps({"manifest": m, "animatic": True}, ensure_ascii=False), encoding="utf-8")
    serve, bundle_s = ka.bundle(_log)
    voz_pub = serve / "public" / m["voice"]  # el bundle se reutiliza: la voz se copia aparte
    voz_pub.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(voice, voz_pub)
    mudo, video = out / "animatic_mudo.mp4", out / "animatic.mp4"
    _log(f"animatic {m['durationInFrames']} frames (1 de cada {ka.NTH}) a ×{ka.SCALE} → {video}")
    render_s = ka.render(serve, props, mudo)
    mux_s = ka.mux_voz(mudo, voice, video)
    tiempos = {"bundle_s": bundle_s, "animatic": {"render_s": render_s, "mux_s": mux_s, "total_s": round(render_s + mux_s, 1),
                                                   "escala": ka.SCALE, "fps": FPS / ka.NTH, "nth": ka.NTH, "crf": ka.CRF, "grano": False}}
    final = Path(a.final).resolve() if a.final else None
    if a.con_final:
        final = out / "final_mudo.mp4"
        pf = out / "props_final.json"
        pf.write_text(json.dumps({"manifest": m}, ensure_ascii=False), encoding="utf-8")
        _log(f"final de referencia {m['durationInFrames']} frames a ×1 → {final}")
        tiempos["final"] = {"render_s": ka.render(serve, pf, final, scale=1, crf=18, nth=1), "escala": 1, "fps": FPS, "crf": 18, "grano": True}
        (out / "manifest.sha1").write_text(sha, encoding="utf-8")
    if "final" in tiempos:
        tiempos["razon"] = round(tiempos["final"]["render_s"] / tiempos["animatic"]["total_s"], 2)
        tiempos["ok"] = tiempos["razon"] >= 10
    kx_gate.save_report(evid / "tiempos.json", tiempos)

    sync: dict = {"manifest_sha1": sha, "audio": ka.sync_audio(video, voice, words)}
    fails = [] if sync["audio"]["ok"] else [f"audio: Δ máx {sync['audio'].get('max_ms')} ms > {ka.DELTA_MAX_MS}"]
    if final:
        ref_sha = final.parent / "manifest.sha1"
        sync["final"] = {"video": str(final), "manifest_sha1": ref_sha.read_text().strip() if ref_sha.exists() else None}
        if sync["final"]["manifest_sha1"] != sha:
            fails.append("el final de referencia no sale del mismo manifest (manifest.sha1 distinto o ausente)")
        sync["imagen"] = ka.sync_imagen(video, final, words, m["scenes"])
        for k in ("karaoke", "cortes"):
            if not sync["imagen"][k]["ok"]:
                fails.append(f"imagen/{k}: Δ máx {sync['imagen'][k].get('max_ms')} ms > {ka.DELTA_MAX_MS}")
        if a.control:
            sync["control_negativo"] = ka.control_negativo(video, final, voice, words, m["scenes"], out)
            if not sync["control_negativo"]["detecta"]:
                fails.append("control negativo: un desfase inyectado pasó la medición")
    else:
        sync["imagen"] = None
        fails.append("sin render final para comparar la imagen (--con-final o --final)")
    if a.whisper:
        sync["whisper"] = ka.sync_whisper(video, words)
    if tiempos.get("ok") is False:
        fails.append(f"tiempo: el final tarda solo ×{tiempos['razon']} lo del animatic (< ×10)")
    sync["fails"] = fails
    kx_gate.save_report(evid / "sync.json", sync)
    kx_gate.contact_sheet(video, evid / "contactsheet.png")
    brief = {"tiempos": tiempos, "audio": {k: sync["audio"][k] for k in ("n", "mediana_ms", "max_ms", "ok")},
             "imagen": sync["imagen"] and {k: {x: sync["imagen"][k][x] for x in ("n", "max_ms", "ok")} for k in ("karaoke", "cortes")},
             "whisper": sync.get("whisper"), "control": (sync.get("control_negativo") or {}).get("detecta"), "fails": fails}
    print(json.dumps(brief, ensure_ascii=False, indent=1))
    print("OK" if not fails else "FALLA")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
