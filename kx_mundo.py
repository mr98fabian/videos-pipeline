"""Mundo por capas para la escena de Tadeo (misión A, Fase C: cine).

    py kx_mundo.py            # genera las capas que falten en assets/kx_sets/rig3/

ComfyUI + FLUX.1-schnell (Q4 GGUF), local y gratis. Licencias verificadas el
2026-12-04 contra la API de Hugging Face: black-forest-labs/FLUX.1-schnell
apache-2.0 · city96/FLUX.1-schnell-gguf apache-2.0 ·
comfyanonymous/flux_text_encoders (T5) apache-2.0 · ae.safetensors (del repo
schnell) apache-2.0 · CLIP-L de OpenAI: MIT (github.com/openai/CLIP).

Semilla FIJA por capa: la misma orden da la misma imagen. Las capas se generan
UNA vez y se commitean; el render no vuelve a generar (determinismo al píxel).
Fondo = placa a sangre; medio y frente = recorte sobre blanco (alfa real), para
que la cámara 2.5D las mueva a distinta velocidad (parallax).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets" / "kx_sets" / "rig3"
ESTILO = ("1930s rubber hose cartoon animation background, hand-inked bold black outlines, flat grayscale fills, "
          "strictly black and white, no color, vintage Fleischer-style ink and paint, clean shapes, no text, no letters, "
          "no characters, no people, no animals")
CAPAS = {
    "fondo": {"seed": 31013, "w": 1152, "h": 2048, "recorte": False,
              "prompt": "interior of a small cozy kitchen seen from the front, back wall with a round clock and a window with "
                        "curtains, a wall calendar, wooden floor boards, warm and simple, empty room, wide composition, "
                        "the lower third is floor"},
    "medio": {"seed": 52021, "w": 1152, "h": 768, "recorte": True,
              "prompt": "a single kitchen counter cabinet with a toaster and a coffee pot on top, isolated object centered on "
                        "a pure white background, full object visible, side view"},
    "frente": {"seed": 77031, "w": 768, "h": 1152, "recorte": True,
               "prompt": "a tall potted plant with big round leaves, isolated object centered on a pure white background, "
                         "full plant visible"},
}


def generar(nombre: str, c: dict) -> Path:
    sys.path.insert(0, str(ROOT.parent / "Videos"))
    import urllib.parse
    import urllib.request
    import comfy_client as K
    dest = OUT / f"{nombre}_crudo.png"
    if dest.exists():
        return dest
    if not K.ensure_server():
        raise SystemExit("ComfyUI no arrancó")
    pid = K._post("/prompt", {"prompt": K._workflow(f"{ESTILO}. {c['prompt']}", c["w"], c["h"], c["seed"])})["prompt_id"]
    fin = time.time() + 600
    while time.time() < fin:
        time.sleep(2)
        h = K._get(f"/history/{pid}")
        if pid in h:
            im = (h[pid].get("outputs", {}).get("9") or {}).get("images")[0]
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""), "type": im.get("type", "output")})
            with urllib.request.urlopen(f"{K.BASE}/view?{q}", timeout=120) as r:
                OUT.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(r.read())
            return dest
    raise SystemExit(f"timeout generando {nombre}")


def a_bn(crudo: Path, recorte: bool) -> Path:
    """Gris por luminancia sobre la recta INK→PAPER; los recortes con alfa (blanco exterior fuera)."""
    import cv2
    import numpy as np
    g = cv2.cvtColor(cv2.imread(str(crudo)), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    ink = np.array([0x11, 0x11, 0x11], np.float32)
    paper = np.array([0xEA, 0xF1, 0xF4], np.float32)  # BGR de #F4F1EA
    bgr = (ink + (paper - ink) * g[..., None]).astype(np.uint8)
    if not recorte:
        out = bgr
    else:
        m = (g < 0.93).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        ff = cv2.copyMakeBorder(1 - m, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=1)
        cv2.floodFill(ff, None, (0, 0), 0)
        dentro = (m | ff[1:-1, 1:-1]).astype(np.uint8)  # el objeto y sus huecos interiores
        n, lab, st, _ = cv2.connectedComponentsWithStats(dentro, connectivity=8)
        if n > 1:
            k = 1 + int(np.argmax(st[1:, 4]))
            dentro = (lab == k).astype(np.uint8)
        alfa = cv2.GaussianBlur(dentro.astype(np.float32), (0, 0), 1.0)
        out = np.dstack([bgr, (alfa * 255).astype(np.uint8)])
    dest = crudo.with_name(crudo.name.replace("_crudo", ""))
    cv2.imwrite(str(dest), out)
    return dest


def main() -> int:
    for n, c in CAPAS.items():
        t = time.perf_counter()
        p = a_bn(generar(n, c), c["recorte"])
        print(f"{n}: {p.relative_to(ROOT)} ({time.perf_counter() - t:.0f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
