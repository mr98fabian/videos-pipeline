"""Evidencia del rig v3 de Tadeo (misión A, Fase A: núcleo con parada).

    py kx_rig3.py            # render + medidas → misiones/evidencia/rig3/

Renderiza el prototipo (KxRig3Proto: idle → sorpresa → desplome, 1080×1920) y
el caminar de perfil (KxRig3Caminar), los frames clave, las siluetas en los
frames de máxima flexión (continuidad: una sola mancha, sin huecos), el mismo
frame dos veces (hash de píxel) y el tiempo de render por frame; la lógica la
mide node (medir3.mjs). Todo a medidas.json, que leen los tests.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
MG = ROOT / "motion_graphics"
EVID = ROOT / "misiones" / "evidencia" / "rig3"
PILOTO = ROOT.parent / "Videos" / "output" / "2026-11-29-kx-piloto-sobregiro" / "final-v2" / "plantilla_heroe.png"
RIG2 = ROOT / "misiones" / "evidencia" / "rig2" / "frame_reaccion.png"
CLAVE = {"idle": 10, "sorpresa": 54, "recula": 86, "desplome": 140}
FLEXION = {"desplome": ("KxRig3Proto", 140), "sorpresa": ("KxRig3Proto", 54), "caminar": ("KxRig3Caminar", 24)}
NPX = "npx.cmd" if sys.platform == "win32" else "npx"


def remotion(*args: str) -> float:
    t = time.perf_counter()
    subprocess.run([NPX, "remotion", *args, "--log=error"], cwd=MG, check=True)
    return time.perf_counter() - t


def still(comp, out, frame, props=None):
    extra = [f"--props={json.dumps(props)}"] if props else []
    return remotion("still", "src/index.jsx", comp, str(out), f"--frame={frame}", *extra)


def sha(p: Path) -> str:
    from PIL import Image
    return hashlib.sha256(Image.open(p).convert("RGB").tobytes()).hexdigest()[:16]


def continuidad(png: Path) -> dict:
    """Silueta negra: cuántas manchas (>200 px) y el mayor hueco cerrado."""
    import cv2
    import numpy as np
    g = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
    m = (g < 60).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    manchas = int((st[1:, 4] > 200).sum())
    inv = (1 - m).astype(np.uint8)
    # el fondo es todo lo blanco conectado con CUALQUIER borde (un brazo que sale del
    # cuadro no convierte el resto del fondo en «hueco»)
    ff = cv2.copyMakeBorder(inv, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=1)
    cv2.floodFill(ff, np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8), (0, 0), 0)
    nh, _, sth, _ = cv2.connectedComponentsWithStats(ff, connectivity=4)
    huecos = sorted((int(a) for a in sth[1:, 4]), reverse=True)
    ys = np.where(m.any(1))[0]
    return {"manchas": manchas, "hueco_max_px": huecos[0] if huecos else 0, "huecos": len(huecos),
            "alto_fraccion": round((ys[-1] - ys[0] + 1) / g.shape[0], 3) if len(ys) else 0}


def holgura_numero(color: Path, sil: Path) -> int:
    """px entre el borde inferior del número rojo y lo más alto de Tadeo (silueta)."""
    import cv2
    import numpy as np
    c = cv2.imread(str(color))
    rojo = (c[:, :, 2] > 150) & (c[:, :, 1] < 90) & (c[:, :, 0] < 100)
    t = cv2.imread(str(sil), cv2.IMREAD_GRAYSCALE) < 60
    if not rojo.any():
        return 9999
    yr = np.where(rojo.any(1))[0].max()
    xs = np.where(rojo.any(0))[0]
    cols = t[:, xs.min():xs.max() + 1]
    yt = np.where(cols.any(1))[0]
    return int(yt.min() - yr) if len(yt) else 9999


def hoja(frames: dict, ruta: Path, w=360, h=640):
    from PIL import Image, ImageDraw
    s = Image.new("RGB", (len(frames) * (w + 10), h + 40), "white")
    d = ImageDraw.Draw(s)
    for i, (k, p) in enumerate(frames.items()):
        s.paste(Image.open(p).convert("RGB").resize((w, h)), (i * (w + 10), 40))
        d.text((i * (w + 10) + 8, 12), k, fill="black")
    s.save(ruta, optimize=True)


def main() -> int:
    EVID.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "misiones" / "evidencia" / "rig2" / "frase.wav", MG / "public" / "rig2_frase.wav")
    m = json.loads(subprocess.run(["node", "src/kx/rig3/medir3.mjs"], cwd=MG, check=True, capture_output=True,
                                  text=True, encoding="utf-8").stdout)
    frames = {}
    t_still = []
    for k, f in CLAVE.items():
        frames[k] = EVID / f"frame_{k}.png"
        t_still.append(still("KxRig3Proto", frames[k], f))
    bis = EVID / "_bis.png"
    still("KxRig3Proto", bis, CLAVE["desplome"])
    m["determinismo_pixel"] = {"a": sha(frames["desplome"]), "b": sha(bis), "igual": sha(frames["desplome"]) == sha(bis)}
    bis.unlink()
    m["silueta"] = {}
    for k, (comp, f) in FLEXION.items():
        p = EVID / f"silueta_{k}.png"
        still(comp, p, f, {"soloTadeo": True})
        m["silueta"][k] = continuidad(p)
    m["holgura_numero_px"] = {}
    for f in (54, 60, 66, 86):
        cp, sp = EVID / f"_h{f}.png", EVID / f"_hs{f}.png"
        still("KxRig3Proto", cp, f)
        still("KxRig3Proto", sp, f, {"soloTadeo": True})
        m["holgura_numero_px"][str(f)] = holgura_numero(cp, sp)
        cp.unlink()
        sp.unlink()
    hoja(frames, EVID / "proto_frames.png")
    hoja({k: EVID / f"silueta_{k}.png" for k in FLEXION}, EVID / "siluetas.png")
    caminar = {f"c{f}": EVID / f"_c{f}.png" for f in (8, 16, 24, 32, 40, 48)}
    for k, p in caminar.items():
        still("KxRig3Caminar", p, int(k[1:]))
    hoja(caminar, EVID / "caminar_frames.png", 240, 427)
    for p in caminar.values():
        p.unlink()
    still("KxRig3Tira", EVID / "tira_caminar.png", 0)
    lado = {"piloto F8 v2": PILOTO, "rig v2": RIG2, "rig v3 (sorpresa)": frames["sorpresa"], "rig v3 (desplome)": frames["desplome"]}
    hoja({k: v for k, v in lado.items() if v.exists()}, EVID / "lado_a_lado.png")
    t_proto = remotion("render", "src/index.jsx", "KxRig3Proto", str(EVID / "proto_rig3.mp4"), "--crf=20")
    t_cam = remotion("render", "src/index.jsx", "KxRig3Caminar", str(EVID / "caminar_rig3.mp4"), "--crf=20")
    m["render"] = {
        "proto_s": round(t_proto, 1), "proto_frames": 170, "s_por_frame": round(t_proto / 170, 3),
        "caminar_s": round(t_cam, 1), "caminar_frames": 60, "still_medio_s": round(sum(t_still) / len(t_still), 1),
        "nota": "1080×1920, render de Remotion con la concurrencia por defecto, en el PC de Fabian; incluye el arranque del bundle",
    }
    (EVID / "medidas.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: m[k] for k in ("patinaje", "determinismo_pixel", "silueta", "render")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
