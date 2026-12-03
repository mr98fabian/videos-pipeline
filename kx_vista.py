"""Traza las vistas 3/4 y perfil de Tadeo DESDE LA HOJA MADRE (misión A, decisión D1 = B).

    py kx_vista.py            # escribe motion_graphics/src/kx/rig2/vistas.json
    py kx_vista.py --debug    # además, misiones/evidencia/rig2/vistas_traza.png

La hoja madre (assets/kx_cast/tadeo/_hojas/model_sheet.png) ya trae el
turnaround dibujado: frente, 3/4 y perfil a la misma escala. Nada se genera:
cada vista se recorta, se reescala ×4 (como la frontal de kx_trazo.py) y se
parte en dos piezas — CABEZA (cara fija de la vista) y TORSO (sin brazos ni
piernas: esos los pone el rig como mangueras). Los cortes son DATOS (VISTAS):
polígonos en px de la hoja, dibujados una vez a ojo sobre la rejilla.
Unidades de salida: las del rig (u, y hacia arriba, origen entre los pies,
1 u = 1,639 px ×4, la escala de la frontal). La vista izquierda es el espejo.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    import cv2
    import numpy as np

    import kx_trazolib as L
except ImportError:  # pragma: no cover - CI sin OpenCV
    cv2 = np = L = None

ROOT = Path(__file__).resolve().parent
HOJA = ROOT / "assets" / "kx_cast" / "tadeo" / "_hojas" / "model_sheet.png"
OUT = ROOT / "motion_graphics" / "src" / "kx" / "rig2" / "vistas.json"
EVID = ROOT / "misiones" / "evidencia" / "rig2"

F = 4
S_PX_POR_U = 1.639        # px ×4 por u: la escala de la frontal (A_RIG de kx_lamina)
INK = 75

# Todo en px de la hoja (sin reescalar). Vista «der» = mira a la derecha de pantalla.
VISTAS = {
    "tres_cuartos": {
        "recorte": (426, 60, 673, 490),
        "cuello_y": 226,
        "torso": [(486, 214), (600, 214), (604, 260), (604, 318), (600, 330), (600, 392), (570, 402),
                  (510, 402), (498, 392), (498, 330), (492, 318), (489, 270)],
        "repintar": [],
        "hombros": [(482, 242), (606, 242)],     # [lejos (pantalla izq), cerca]
        "caderas": [(518, 392), (580, 392)],
        "ojos": [{"c": (525, 165), "r": (22, 30)}, {"c": (590, 170), "r": (12, 26)}],
        "boca": (565, 200),
        "cola": (500, 362),
    },
    "perfil": {
        "recorte": (769, 60, 980, 490),
        "cuello_y": 226,
        "torso": [(818, 214), (888, 214), (902, 270), (908, 330), (898, 385), (870, 402), (825, 402),
                  (808, 370), (806, 300), (812, 250)],
        # el brazo cercano y su guante tapan el torso: se repintan con el tono de debajo
        "repintar": [
            {"poly": [(824, 230), (867, 230), (867, 412), (824, 412)], "tono": "T_FUR"},
            {"poly": [(867, 334), (896, 334), (896, 412), (867, 412)], "tono": "T_CREAM"},
        ],
        "hombros": [(842, 242), (848, 242)],
        "caderas": [(832, 392), (858, 392)],
        "ojos": [{"c": (903, 170), "r": (13, 25)}],
        "boca": (905, 200),
        "cola": (812, 355),
    },
}


def _papel_de(tono: str) -> float:
    return 251.0 * (1 - L.RECTA * L.TONOS[tono])


def _mascara_poly(shape, poly, x0, y0):
    m = np.zeros(shape, np.uint8)
    pts = np.array([[(x - x0) * F, (y - y0) * F] for x, y in poly], np.int32)
    cv2.fillPoly(m, [pts], 1)
    return m.astype(bool)


def pieza_px(cal, g, sil, zona, ink):
    """Rellenos por tono plano POR PÍXEL (no por región: al repintar no hay tinta que
    separe pelaje y peto) + tinta copiada como isolínea, en u."""
    frac = L.fraccion_tono(g, sil, ink, 6)
    idx = L.cuantiza(frac)
    rellenos = []
    area = {int(t): int((zona & ~ink & (idx == t)).sum()) for t in np.unique(idx[zona & ~ink])}
    base = max(area, key=area.get)
    rellenos.append({"tono": L.TN[base], "caminos": L.poly_ccomp(cal, zona, eps=0.6, suav=1.0)})
    for t in sorted(area, key=lambda t: -area[t]):
        if t == base or area[t] < 400:
            continue
        m = zona & ~ink & (idx == t)
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, L.disk(3))
        m = cv2.dilate(m, L.disk(5)).astype(bool) & zona
        caminos = L.poly_ccomp(cal, m, eps=0.6, suav=1.0)
        if caminos:
            rellenos.append({"tono": L.TN[t], "caminos": caminos})
    return {"rellenos": rellenos, "tinta": L.poly_iso(cal, g, zona)}


def trazar_vista(nombre: str, v: dict):
    hoja = cv2.imread(str(HOJA), cv2.IMREAD_GRAYSCALE)
    x0, y0, x1, y1 = v["recorte"]
    g = cv2.resize(hoja[y0:y1, x0:x1], None, fx=F, fy=F, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    # las reglas grises de la hoja cortan el papel: la silueta es la mayor mancha
    # oscura cerrada (no un relleno desde la esquina)
    osc = cv2.morphologyEx((g < 190).astype(np.uint8), cv2.MORPH_CLOSE, L.disk(4))
    sil = L.fill_holes(L.mayor(osc.astype(bool)))
    # suelo y centro: las filas más bajas de la silueta (los pies)
    ys, xs = np.where(sil)
    suelo = float(ys.max())
    pie = sil[int(suelo) - 40: int(suelo) + 1]
    pxs = np.where(pie.any(0))[0]
    cal = {"xc": float((pxs.min() + pxs.max()) / 2), "suelo": suelo, "s": S_PX_POR_U}
    for r in v["repintar"]:
        m = _mascara_poly(g.shape, r["poly"], x0, y0) & sil
        g[m] = _papel_de(r["tono"])
    g8 = np.clip(g, 0, 255).astype(np.uint8)
    ink = (g8 < INK) & sil
    cab = sil & (np.arange(g.shape[0])[:, None] < (v["cuello_y"] - y0) * F)
    torso = sil & _mascara_poly(g.shape, v["torso"], x0, y0)
    a_u = lambda p: [round(float(c), 1) for c in L.to_u(cal, np.array([[(p[0] - x0) * F, (p[1] - y0) * F]], float))[0]]  # noqa: E731
    out = {
        "cabeza": pieza_px(cal, g8, sil, cab, ink),
        "torso": pieza_px(cal, g8, sil, torso, ink),
        "anclas": {
            "cuello": a_u((sum(p[0] for p in v["torso"][:2]) / 2, v["cuello_y"])),
            "hombros": [a_u(p) for p in v["hombros"]],
            "caderas": [a_u(p) for p in v["caderas"]],
            "ojos": [{"c": a_u(o["c"]), "r": [round(r * F / S_PX_POR_U, 1) for r in o["r"]]} for o in v["ojos"]],
            "boca": a_u(v["boca"]),
            "cola": a_u(v["cola"]),
            "alto_u": round((suelo - ys.min()) / S_PX_POR_U, 1),
        },
    }
    return out, (g8, cab, torso, cal)


def debug_png(capas: dict) -> None:
    filas = []
    for nombre, (g, cab, torso, _) in capas.items():
        vis = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR).astype(np.float32)
        vis[cab] = 0.6 * vis[cab] + 0.4 * np.array([255, 120, 0])
        vis[torso & ~cab] = 0.6 * vis[torso & ~cab] + 0.4 * np.array([0, 160, 255])
        filas.append(cv2.resize(vis.astype(np.uint8), None, fx=0.5, fy=0.5))
    h = max(f.shape[0] for f in filas)
    filas = [cv2.copyMakeBorder(f, 0, h - f.shape[0], 0, 20, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for f in filas]
    EVID.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(EVID / "vistas_traza.png"), np.hstack(filas))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args(argv)
    if cv2 is None:
        print("kx_vista: falta OpenCV")
        return 2
    datos, capas = {}, {}
    for n, v in VISTAS.items():
        datos[n], capas[n] = trazar_vista(n, v)
        c = datos[n]
        print(f"{n}: cabeza {len(c['cabeza']['rellenos'])} tonos / {len(c['cabeza']['tinta'])} tintas · "
              f"torso {len(c['torso']['rellenos'])} tonos · alto {c['anclas']['alto_u']} u")
    datos["_nota"] = "GENERADO por kx_vista.py desde la hoja madre. No editar a mano."
    OUT.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if a.debug:
        debug_png(capas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
