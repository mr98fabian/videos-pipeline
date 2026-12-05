"""Evidencia del rig v2 de Tadeo (misión A, Fase 1).

    py kx_rig2.py            # render + medidas → misiones/evidencia/rig2/

Renderiza la escena de prueba (KxRig2Escena, 1080×1920, 30 fps), los frames
clave, la silueta para medir el alto de Tadeo, el mismo frame dos veces
(determinismo de píxel) y el lado a lado con el piloto F8 v2; mide con node la
lógica (patinaje, en dos, holds) y lo escribe todo en medidas.json, que los
tests leen en la CI (allí no hay node_modules).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
MG = ROOT / "motion_graphics"
EVID = ROOT / "misiones" / "evidencia" / "rig2"
PILOTO = ROOT.parent / "Videos" / "output" / "2026-11-29-kx-piloto-sobregiro" / "final-v2" / "plantilla_heroe.png"
CLAVE = {"entrada": 20, "reaccion": 86, "hold": 112, "narrador": 150}
NPX = "npx.cmd" if sys.platform == "win32" else "npx"


def remotion(*args: str) -> None:
    subprocess.run([NPX, "remotion", *args, "--log=error"], cwd=MG, check=True)


def still(comp: str, out: Path, frame: int, props: dict | None = None) -> Path:
    extra = [f"--props={json.dumps(props)}"] if props else []
    remotion("still", "src/index.jsx", comp, str(out), f"--frame={frame}", *extra)
    return out


def sha(p: Path) -> str:
    from PIL import Image
    return hashlib.sha256(Image.open(p).convert("RGB").tobytes()).hexdigest()[:16]


def alto_tadeo(png: Path) -> dict:
    from PIL import Image
    im = Image.open(png).convert("L")
    w, h = im.size
    px = im.load()
    filas = [y for y in range(h) if any(px[x, y] < 60 for x in range(0, w, 3))]
    return {"top": filas[0], "bottom": filas[-1], "fraccion": round((filas[-1] - filas[0] + 1) / h, 3)}


def rojo(png: Path) -> float:
    from PIL import Image
    im = Image.open(png).convert("RGB")
    b = im.tobytes()
    n = sum(1 for i in range(0, len(b), 3) if b[i] > 150 and b[i + 1] < 90 and b[i + 2] < 100)
    return round(n / (im.width * im.height), 4)


def hoja(frames: dict, piloto: Path | None) -> None:
    from PIL import Image, ImageDraw
    w, h = 360, 640
    celdas = [(k, Image.open(p).convert("RGB").resize((w, h))) for k, p in frames.items()]
    s = Image.new("RGB", (len(celdas) * (w + 10), h + 40), "white")
    d = ImageDraw.Draw(s)
    for i, (k, im) in enumerate(celdas):
        s.paste(im, (i * (w + 10), 40))
        d.text((i * (w + 10) + 8, 10), k, fill="black")
    s.save(EVID / "escena_frames.png", optimize=True)
    if piloto and piloto.exists():
        a = Image.open(piloto).convert("RGB").resize((540, 960))
        b = Image.open(frames["reaccion"]).convert("RGB").resize((540, 960))
        lado = Image.new("RGB", (1090, 1000), "white")
        lado.paste(a, (0, 40))
        lado.paste(b, (550, 40))
        d = ImageDraw.Draw(lado)
        d.text((10, 10), "piloto F8 v2 (heroe)", fill="black")
        d.text((560, 10), "rig v2 (reaccion max.)", fill="black")
        lado.save(EVID / "lado_a_lado.png", optimize=True)


def main() -> int:
    EVID.mkdir(parents=True, exist_ok=True)
    # la voz qw_korex de la frase vive en la evidencia; Remotion la sirve desde public/
    import shutil
    shutil.copyfile(EVID / "frase.wav", MG / "public" / "rig2_frase.wav")
    medidas = json.loads(subprocess.run(["node", "src/kx/rig2/medir.mjs"], cwd=MG, check=True,
                                        capture_output=True, text=True, encoding="utf-8").stdout)
    frames = {k: still("KxRig2Escena", EVID / f"frame_{k}.png", f) for k, f in CLAVE.items()}
    sil = still("KxRig2Escena", EVID / "silueta_reaccion.png", CLAVE["reaccion"], {"soloTadeo": True})
    dos = still("KxRig2Escena", EVID / "_reaccion_bis.png", CLAVE["reaccion"])
    medidas["determinismo_pixel"] = {"a": sha(frames["reaccion"]), "b": sha(dos), "igual": sha(frames["reaccion"]) == sha(dos)}
    dos.unlink()
    medidas["alto_tadeo_reaccion"] = alto_tadeo(sil)
    medidas["rojo_fraccion"] = {k: rojo(p) for k, p in frames.items()}
    hoja(frames, PILOTO)
    remotion("render", "src/index.jsx", "KxRig2Escena", str(EVID / "escena_rig2.mp4"), "--crf=20")
    (EVID / "medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: medidas[k] for k in ("patinaje_escena", "frames_rotos_en_dos", "determinismo_pixel", "alto_tadeo_reaccion", "rojo_fraccion")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
