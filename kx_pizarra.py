"""Fase 3 de la Misión 0001: pizarra pro — render de prueba + evidencia.

    py kx_pizarra.py [carpeta_con_voz]

Toma los segundos 6-18 del piloto del sobregiro (voz real qw_korex), resuelve
cada elemento de la pizarra contra la palabra que lo nombra en `words.json`,
renderiza la composición KxPizarra (solo Remotion: ni Flow ni Wan) y corre:
  (a) determinismo: dos huellas en procesos separados, misma semilla → mismo hash;
  (b) sincronía: el primer trazo de cada elemento a ≤120 ms de su palabra;
  (c) el gate de la Fase 1 sobre el MP4: paleta, rojo ≤8 %, zona segura 0.
Evidencia en misiones/evidencia/0001-fase3/ (props, huella, gate, hojas);
el MP4 en output/<fecha>-kx-pizarra/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
MG = ROOT / "motion_graphics"
HUELLA_JS = MG / "src" / "kx" / "pizarra" / "huella.mjs"
PILOT = ROOT / "output" / "2026-11-29-kx-piloto-sobregiro"  # voz del guion aprobado (Fase 8)
EVID = ROOT / "misiones" / "evidencia" / "0001-fase3"
T0, T1 = 6.0, 18.0
FPS = 30
SEED = 20261129
SYNC_TOL_MS = 120

# La pizarra del sobregiro. `cue` = palabra (normalizada) que nombra el
# elemento y su aparición dentro del tramo. Nada se dibuja antes de ser nombrado.
# idea 0: el gesto de la casa, mito → X → verdad. idea 1: la cuenta del cargo,
# que tiene que cerrar con los números del guion: $5 − $6 = −$1; −$1 − $35 = −$36
# (el cargo RESTA: «-$35», no «+$35»; corrección C1 de la auditoría del 29 nov).
# idea 2: la escalada (varias compras).
# Fase 8: palabras cortas y cues movidos para dar aire a la mano (misiones/guion-piloto-58s.md):
# BLOQUEO en vez de BLOQUEADO (APROBADO se queda: con «ni dudó» ya cabe; «OK» no tiene esqueleto, no hay K), la raya de -$35 en «sobregiro», =-$36 en «si», ×3 en «chiquitas», sin COMPRAS.
SPEC = [
    {"id": "mito", "kind": "text", "text": "BLOQUEO", "cue": ["bloqueo", 1], "x": 110, "y": 330, "cap": 80, "ink": "ink", "idea": 0},
    {"id": "tache", "kind": "x", "ref": "mito", "cue": ["aprobo", 1], "ink": "debt", "idea": 0},
    {"id": "verdad", "kind": "text", "text": "APROBADO", "cue": ["proposito", 1], "x": 110, "y": 470, "cap": 80, "ink": "ink", "idea": 0},
    {"id": "arrastre", "kind": "text", "text": "-$1", "cue": ["arrastre", 1], "x": 110, "y": 620, "cap": 96, "ink": "ink", "idea": 1},
    {"id": "cargo", "kind": "text", "text": "-$35", "cue": ["treinta", 1], "x": 380, "y": 620, "cap": 96, "ink": "ink", "idea": 1},
    {"id": "subraya", "kind": "line", "ref": "cargo", "cue": ["sobregiro", 1], "ink": "ink", "idea": 1},
    {"id": "total", "kind": "text", "text": "=-$36", "cue": ["si", 1], "x": 110, "y": 775, "cap": 110, "ink": "ink", "idea": 1},
    # ×3 al lado del total (revisión cuadro por cuadro, 29 nov): en y=925 quedaba pegado al
    # karaoke de 3 renglones y el marcador tapaba «HICISTE».
    {"id": "veces", "kind": "text", "text": "×3", "cue": ["chiquitas", 1], "x": 560, "y": 805, "cap": 60, "ink": "ink", "idea": 2},
]


# La cuenta que escribe la pizarra, con sus números SACADOS DEL GUION (corrección C1).
# Cada cifra lleva la frase del guion que la dice: si el guion cambia y la frase ya no
# está, el chequeo falla antes de renderizar en vez de pintar un número que nadie dijo.
CUENTA = {"saldo": (5, "cinco dolares"), "compra": (6, "cafe de seis"), "cargo": (35, "treinta y cinco dolares")}
# qué cifra tiene que escribir cada elemento de la cuenta
CUENTA_SPEC = {
    "arrastre": lambda c: c["saldo"] - c["compra"],           # $5 − $6 = −$1
    "cargo": lambda c: -c["cargo"],                            # el cargo RESTA
    "total": lambda c: c["saldo"] - c["compra"] - c["cargo"],  # −$1 − $35 = −$36
}
_MONTO = re.compile(r"^(=)?([+\-−])?\$(\d+)$")


def _fmt(v: int) -> str:
    return f"{'-' if v < 0 else '+'}${abs(v)}"


def check_cuenta(spec: list[dict] | None = None, texto: str | None = None) -> list[str]:
    """La matemática de la pizarra: cada ecuación cierra y cada cifra es la del guion.

    - dentro de cada idea, los montos antes de un «=…» tienen que sumar ese total;
    - todo monto lleva signo (un «$35» suelto no dice si suma o resta);
    - los elementos de CUENTA_SPEC escriben exactamente la cifra que sale de CUENTA;
    - con `texto` (el guion), cada número de CUENTA tiene que aparecer dicho en él.
    Pura y sin render: se llama antes de producir (kx_pizarra, kx_montaje) y en el gate."""
    spec = SPEC if spec is None else spec
    fallos: list[str] = []
    vals = {k: v for k, (v, _) in CUENTA.items()}
    if texto is not None:
        t = " ".join(n for n in (norm(w) for w in texto.split()) if n)
        for k, (v, frase) in CUENTA.items():
            if frase not in t:
                fallos.append(f"cuenta: el guion no dice «{frase}» ({k} = {v}): la pizarra escribiría una cifra que nadie dijo")
    terms: dict[int, list[tuple[int, str]]] = {}
    for el in spec:
        if el.get("kind") != "text":
            continue
        m = _MONTO.match(el["text"])
        if not m:
            continue
        eq, signo, n = m.group(1), m.group(2), int(m.group(3))
        if not signo:
            fallos.append(f"cuenta: «{el['text']}» ({el['id']}) no lleva signo")
            continue
        v = -n if signo in "-−" else n
        if el["id"] in CUENTA_SPEC:
            esperado = CUENTA_SPEC[el["id"]](vals)
            if v != esperado:
                fallos.append(f"cuenta: «{el['text']}» ({el['id']}) no cuadra con el guion: "
                              f"tiene que ser «{'=' if eq else ''}{_fmt(esperado)}»")
        idea = terms.setdefault(el.get("idea", 0), [])
        if eq:
            suma = sum(x for x, _ in idea)
            if not idea or suma != v:
                lhs = " ".join(s for _, s in idea) or "(nada)"
                fallos.append(f"cuenta: la pizarra no cierra: {lhs} = {_fmt(suma)}, pero escribe «{el['text']}»")
            idea.clear()
        else:
            idea.append((v, el["text"]))
    return fallos


def norm(word: str) -> str:
    w = unicodedata.normalize("NFKD", word.lower())
    return "".join(c for c in w if c.isalnum() and not unicodedata.combining(c))


def words_slice(words: list, t0: float = T0, t1: float = T1) -> list[list]:
    """[[start, end, word], ...] del tramo, en segundos relativos al tramo."""
    return [[round(s - t0, 4), round(e - t0, 4), w] for s, e, w in words if t0 <= s < t1]


def cue_ms(words: list[list], cue: list) -> int:
    """startMs (relativo al tramo) de la n-ésima aparición de la palabra."""
    word, nth = cue
    hits = [s for s, _, w in words if norm(w) == word]
    if len(hits) < nth:
        raise ValueError(f"pizarra: «{word}» #{nth} no aparece en el tramo")
    return round(hits[nth - 1] * 1000)


def resolve(spec: list[dict], words: list[list]) -> list[dict]:
    return [{**{k: v for k, v in el.items() if k != "cue"}, "cue": el["cue"], "startMs": cue_ms(words, el["cue"])}
            for el in spec]


def huella(props_path: Path, seed: int | None = None) -> dict:
    cmd = ["node", str(HUELLA_JS), str(props_path)] + (["--seed", str(seed)] if seed is not None else [])
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=True, timeout=300)
    return json.loads(r.stdout)


def check_sync(props: dict, h: dict) -> tuple[list[str], list[dict]]:
    """(b) el primer trazo visible de cada elemento contra su palabra en words.json."""
    fails, rows = [], []
    by_id = {e["id"]: e for e in h["elements"]}
    for el in props["elements"]:
        word_ms = cue_ms(props["words"], el["cue"])  # independiente de el["startMs"]
        got = by_id[el["id"]]["firstFrameMs"]
        delta = None if got is None else got - word_ms
        ok = delta is not None and abs(delta) <= SYNC_TOL_MS
        rows.append({"id": el["id"], "word": el["cue"][0], "word_ms": word_ms, "first_stroke_ms": got,
                     "delta_ms": delta, "ok": ok})
        if not ok:
            fails.append(f"sincronía: {el['id']} a {delta} ms de «{el['cue'][0]}»")
    return fails, rows


def check_determinism(props_path: Path, seed: int) -> tuple[list[str], dict]:
    """(a) dos procesos con la misma semilla → mismo hash; otra semilla → otro."""
    a, b, c = huella(props_path), huella(props_path), huella(props_path, seed + 1)
    fails = []
    if a["hash"] != b["hash"]:
        fails.append("determinismo: misma semilla, hash distinto")
    if a["hash"] == c["hash"]:
        fails.append("determinismo: la semilla no cambia el trazo")
    return fails, {"hash_run1": a["hash"], "hash_run2": b["hash"], "hash_seed_plus_1": c["hash"]}


def strip(frames: list[Path], dst: Path, thumb_w: int = 360) -> Path:
    import cv2

    imgs = []
    for p in frames:
        im = cv2.imread(str(p))
        h = round(im.shape[0] * thumb_w / im.shape[1])
        im = cv2.resize(im, (thumb_w, h), interpolation=cv2.INTER_AREA)
        cv2.putText(im, p.stem.replace("frame_", ""), (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (17, 17, 17), 2)
        imgs.append(im)
    cv2.imwrite(str(dst), cv2.hconcat(imgs))
    return dst


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?", default=str(PILOT))
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args()
    import kx_captions
    import kx_gate

    src = Path(a.src)
    voice = next(p for p in (src / "voice.wav", src / "voice.mp3") if p.exists())
    all_words = json.loads((src / "words.json").read_text(encoding="utf-8"))
    words = words_slice(all_words)
    malos = check_cuenta(SPEC, " ".join(w[2] for w in all_words))
    if malos:  # antes de renderizar nada
        print("\n".join(malos))
        return 1

    out = ROOT / "output" / f"{dt.date.today():%Y-%m-%d}-kx-pizarra"
    out.mkdir(parents=True, exist_ok=True)
    EVID.mkdir(parents=True, exist_ok=True)
    pub = MG / "public" / "kxm" / "pizarra"  # ignorado por git
    pub.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{T0}", "-t", f"{T1 - T0}", "-i", str(voice),
                    "-ar", "48000", str(pub / "voice.wav")], check=True, timeout=120)

    caps = []
    for c in kx_captions.from_tts(all_words, until_s=T1):
        if c["startMs"] >= T0 * 1000:
            s, e = c["startMs"] - round(T0 * 1000), c["endMs"] - round(T0 * 1000)
            caps.append({**c, "text": (" " if caps else "") + c["text"].strip(), "startMs": s, "endMs": e, "timestampMs": s})

    props = {"voice": "kxm/pizarra/voice.wav", "seed": a.seed, "fps": FPS,
             "durationInFrames": round((T1 - T0) * FPS), "tramo_s": [T0, T1],
             "elements": resolve(SPEC, words), "captions": caps, "words": words}
    props_path = EVID / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy2(props_path, out / "props.json")

    report: dict = {"seed": a.seed, "tramo_s": [T0, T1]}
    fails: list[str] = []

    f, info = check_determinism(props_path, a.seed)
    fails += f
    report["determinismo"] = info
    h = huella(props_path)
    (EVID / "huella.json").write_text(json.dumps(h, ensure_ascii=False, indent=1), encoding="utf-8")
    f, rows = check_sync(props, h)
    fails += f
    report["sincronia"] = rows
    report["ancho"] = h["width"]
    report["escala_mano"] = {e["id"]: e["scale"] for e in h["elements"]}

    video = out / "video.mp4"
    subprocess.run(["npx", "remotion", "render", "src/index.jsx", "KxPizarra", str(video),
                    f"--props={props_path}", "--crf=18", "--log=error"], cwd=MG, check=True, shell=True, timeout=1800)

    # Hoja del trazo: inicio (la primera palabra a medio escribir), mitad, completo.
    el0 = h["elements"][0]
    marks = {"inicio": el0["firstFrame"] + 12,
             "mitad": round((props["elements"][3]["startMs"] + 400) / 1000 * FPS),
             "completo": props["durationInFrames"] - 1}
    stills = []
    for name, fr in marks.items():
        png = out / f"frame_{name}.png"
        subprocess.run(["npx", "remotion", "still", "src/index.jsx", "KxPizarra", str(png), f"--props={props_path}",
                        f"--frame={fr}", "--log=error"], cwd=MG, check=True, shell=True, timeout=600)
        stills.append(png)
    strip(stills, EVID / "trazo_frames.png")
    report["trazo_frames"] = marks

    for name, fn in (("palette_still", lambda: kx_gate.check_palette_image(stills[-1], [])),
                     ("palette", lambda: kx_gate.check_palette(video, [])),
                     ("safe_zone", lambda: kx_gate.check_safe_zone(video))):
        f, info = fn()
        fails += f
        report[name] = info
    report["fails"] = fails
    kx_gate.contact_sheet(video, EVID / "contactsheet.png")
    kx_gate.save_report(EVID / "gate.json", report)
    print(json.dumps({k: v for k, v in report.items() if k not in ("sincronia", "ancho")}, ensure_ascii=False, indent=1))
    for r in rows:
        print(f"  {'OK ' if r['ok'] else 'MAL'} {r['id']:<9} «{r['word']}» palabra {r['word_ms']} ms · trazo {r['first_stroke_ms']} ms · Δ {r['delta_ms']}")
    print("OK" if not fails else "FALLA")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
