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
Audio: solo la voz (la cadena de sonido es la Fase 5). Sustituye, cuando la Fase 5
tenga el sonido, a `korex_motion.py` → KorexMotion (LEGACY, queda de referencia).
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
PILOT = ROOT / "output" / "2026-11-21-el-banco-no-te-bloque-la-compra-por-erro"
GUION = ROOT / "scripts" / "korex-sobregiro-cortesia.json"
EVID = ROOT / "misiones" / "evidencia" / "0001-fase4"
FPS = 30
SEED = 20261129
PLANTILLAS = ("hook", "tadeo", "pizarra", "heroe", "giro", "cierre")
LOOP_MAX_DIFF = 2.0  # media de |Δ| (0-255) entre frame 0 y el último, fuera del karaoke: solo el grano
CAPTION_BAND = (1008, 1248)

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
    {"id": "mito2", "kind": "text", "text": "SOBREGIRO", "cue": ["apagarlo", 1], "x": 120, "y": 420, "cap": 84, "ink": "ink", "idea": 0},
    {"id": "tache2", "kind": "x", "ref": "mito2", "cue": ["llama", 1], "ink": "debt", "idea": 0},
    {"id": "verdad2", "kind": "text", "text": "DECLINAR", "cue": ["declinar", 1], "x": 120, "y": 600, "cap": 84, "ink": "ink", "idea": 0},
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
    return [{**el, "startMs": kp.cue_ms(sl, el["cue"]) + round(t0 * 1000)} for el in spec]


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


def check_palette_escenas(video: Path, manifest: dict, lay: dict, fps: float = 6) -> tuple[list[str], dict]:
    import kx_gate

    spans = char_boxes_at(manifest, lay)
    worst_off = worst_debt = 0.0
    worst_t, cpx, carea, frames = 0.0, 0, 0, 0
    for t, img in kx_gate._frames(video, fps):
        f = round(t * FPS)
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
    a = ap.parse_args()
    import kx_gate

    data = json.loads(Path(a.guion).read_text(encoding="utf-8"))
    src = Path(a.src)
    voice = next(p for p in (src / "voice.wav", src / "voice.mp3") if p.exists())
    words = json.loads((src / "words.json").read_text(encoding="utf-8"))
    out = Path(a.out) if a.out else ROOT / "output" / f"{dt.date.today():%Y-%m-%d}-kx-montaje"
    evid = Path(a.evid)
    out.mkdir(parents=True, exist_ok=True)
    evid.mkdir(parents=True, exist_ok=True)
    pub = MG / "public" / "kxm" / "montaje"  # ignorado por git
    pub.mkdir(parents=True, exist_ok=True)
    shutil.copy2(voice, pub / voice.name)

    plan = PLAN_SOBREGIRO if Path(a.guion).name == GUION.name else None
    m = build_manifest(data, words, f"kxm/montaje/{voice.name}", plan)
    props = evid / "props.json"
    props.write_text(json.dumps({"manifest": m}, ensure_ascii=False, indent=1), encoding="utf-8")
    lay = layout()
    (evid / "layout.json").write_text(json.dumps(lay, ensure_ascii=False, indent=1), encoding="utf-8")

    video = out / "video.mp4"
    _log(f"render {m['durationInFrames']} frames → {video}")
    import time
    t = time.time()
    subprocess.run(["npx", "remotion", "render", "src/index.jsx", "KxVideo", str(video), f"--props={props}",
                    "--crf=18", "--log=error"], cwd=MG, check=True, shell=True, timeout=3600)
    render_s = round(time.time() - t, 1)

    report: dict = {"render_s": render_s, "frames": m["durationInFrames"], "duracion_s": round(m["durationInFrames"] / FPS, 2)}
    fails: list[str] = []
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
                     ("safe_zone", lambda: kx_gate.check_safe_zone(video))):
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


if __name__ == "__main__":
    raise SystemExit(main())
