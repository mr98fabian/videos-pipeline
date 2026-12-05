"""Bucle correctivo (rig v3, Fase B): un dibujo corregido entra como SWAP re-skineado.

    py kx_correctivo.py --id torso_retrazado --parte torso --desde-hoja
    py kx_correctivo.py --id torso_desplome --parte torso --png corr.png --caja 120 300 520 760
    py kx_correctivo.py --id torso_desplome --parte torso --generar "Tadeo's torso hunched forward ..."  # paga (Gemini)

Si un momento se deforma mal, se dibuja (o se genera con IA, con la hoja madre de
referencia) la parte corregida, se traza aquí con el mismo trazador de las vistas
(tonos planos + tinta) en unidades del rig, y se guarda en
motion_graphics/src/kx/rig3/swaps.json. Al dibujar, rig.js le pone a cada punto
los pesos de los MISMOS huesos (re-skin): el swap sigue el movimiento, no es una
imagen plana pegada. Una pose lo pide con `"swaps": ["<id>"]`.

`--desde-hoja` retraza la parte desde la hoja madre DENTRO del contorno del rig
(prueba del camino completo sin gastar: debe salir casi idéntica).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import cv2
import numpy as np

import kx_trazolib as L
import kx_vista as V

ROOT = Path(__file__).resolve().parent
HOJA = ROOT / "assets" / "kx_cast" / "tadeo" / "_hojas" / "model_sheet.png"
TRAZA_JS = ROOT / "motion_graphics" / "src" / "kx" / "tadeo" / "traza.js"
SWAPS = ROOT / "motion_graphics" / "src" / "kx" / "rig3" / "swaps.json"
EVID = ROOT / "misiones" / "evidencia" / "rig3" / "correctivos"
PARTES = {"torso": lambda T: T["torso"]["forma"]}


def traza() -> dict:
    s = TRAZA_JS.read_text(encoding="utf-8")
    return json.loads(s[s.index("{"): s.rindex("}") + 1])


def mascara_poly(shape, polys_u, cal) -> np.ndarray:
    m = np.zeros(shape, np.uint8)
    for p in polys_u:
        cv2.fillPoly(m, [np.round(L.to_px(cal, np.array(p, float))).astype(np.int32)], 1)
    return m.astype(bool)


def desde_hoja(T: dict, parte: str):
    """Recorte frontal ×4 de la hoja (el de kx_trazo) y su calibración px→u."""
    e = T["escala"]
    x0, y0, x1, y1 = e["recorte"]
    hoja = cv2.imread(str(HOJA), cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(hoja[y0:y1, x0:x1], None, fx=e["F"], fy=e["F"], interpolation=cv2.INTER_CUBIC)
    cal = {"xc": e["xc_px"], "suelo": e["suelo_px"], "s": e["px_por_u"]}
    zona = mascara_poly(g.shape, PARTES[parte](T), cal)
    return g, cal, zona


def desde_png(T: dict, parte: str, png: Path, caja):
    """Un dibujo nuevo: su mancha en `caja` se ajusta a la caja de la parte del rig (alto y centro)."""
    g = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
    x0, y0, x1, y1 = caja
    m = np.zeros(g.shape, bool)
    m[y0:y1, x0:x1] = True
    osc = cv2.morphologyEx(((g < 190) & m).astype(np.uint8), cv2.MORPH_CLOSE, L.disk(4))
    zona = L.fill_holes(L.mayor(osc.astype(bool)))
    ys, xs = np.where(zona)
    pts = np.array([q for p in PARTES[parte](T) for q in p])
    alto_u = pts[:, 1].max() - pts[:, 1].min()
    s = (ys.max() - ys.min()) / alto_u
    cal = {"s": s, "xc": (xs.min() + xs.max()) / 2 - s * (pts[:, 0].max() + pts[:, 0].min()) / 2,
           "suelo": ys.max() + s * pts[:, 1].min()}
    return g, cal, zona


def generar(prompt: str, destino: Path) -> Path:
    """Genera la parte corregida con Gemini (la hoja madre de referencia). Paga: anota el costo."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import generar_lamina as G
    llave = G.leer_llave(ROOT, dict(__import__("os").environ))
    if not llave:
        raise SystemExit("falta GEMINI_API_KEY")
    resp = G.llamar_api(G.MODELO, G.construir_cuerpo(f"{G.ESTILO}\n\n{prompt}", HOJA.read_bytes()), llave)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(G.extraer_imagen(resp))
    return destino


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--id", required=True)
    ap.add_argument("--parte", choices=list(PARTES), default="torso")
    ap.add_argument("--poses", nargs="*", default=[], help="poses que lo piden")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--desde-hoja", action="store_true")
    src.add_argument("--png", type=Path)
    src.add_argument("--generar", metavar="PROMPT")
    ap.add_argument("--caja", nargs=4, type=int, help="x0 y0 x1 y1 de la parte en el png")
    a = ap.parse_args(argv)
    T = traza()
    if a.desde_hoja:
        g, cal, zona = desde_hoja(T, a.parte)
        origen = "hoja madre (retrazado dentro del contorno del rig)"
    else:
        png = a.png or generar(a.generar, EVID / f"{a.id}.png")
        if not a.caja:
            raise SystemExit("--caja es obligatoria con un png")
        g, cal, zona = desde_png(T, a.parte, png, a.caja)
        origen = f"{'IA (Gemini)' if a.generar else 'dibujo'}: {png.name}"
    sil = L.fill_holes(L.mayor(cv2.morphologyEx((g < 190).astype(np.uint8), cv2.MORPH_CLOSE, L.disk(4)).astype(bool)))
    ink = (g < V.INK) & sil
    pieza = V.pieza_px(cal, g, sil | zona, zona, ink)
    datos = json.loads(SWAPS.read_text(encoding="utf-8")) if SWAPS.exists() else {"_nota": "", "swaps": {}}
    datos["_nota"] = "GENERADO por kx_correctivo.py. Partes corregidas que entran como swap re-skineado (mismos huesos)."
    datos["swaps"][a.id] = {"parte": a.parte, "poses": a.poses, "origen": origen, "piel": pieza}
    SWAPS.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{a.id}: {len(pieza['rellenos'])} tonos, {len(pieza['tinta'])} tintas → {SWAPS.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
