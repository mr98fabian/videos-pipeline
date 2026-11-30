"""Fase 4 (plantillas): rebote ACENTO en los sitios de las plantillas, rojo fuera
de la caja de Tadeo + 24 px y el gate del montaje.

Corren en CI con `node` puro sobre layout.js (sin npm ni render); el gate del
MP4 se compara contra la evidencia commiteada en misiones/evidencia/0001-fase4/.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import kx_montaje as km  # noqa: E402

EVID = ROOT / "misiones" / "evidencia" / "0001-fase4"
SAFE = (48, 216, 936, 1480)
PLANT = ROOT / "motion_graphics" / "src" / "kx" / "plantillas"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")


@pytest.fixture(scope="module")
def lay():
    return km.layout()


@needs_node
def test_rebote_acento_cabe_en_la_zona_segura(lay):
    """Caja de la pose con las manos ×1,25 (ACENTO) y el cuerpo ×1,12 (beat), en
    cada sitio donde una plantilla pone a Tadeo y para cada pose que admite."""
    n = 0
    for sitio, poses in lay["rebote"].items():
        for pose, b in poses.items():
            n += 1
            assert SAFE[0] <= b["x0"] and b["x1"] <= SAFE[2] and SAFE[1] <= b["y0"] and b["y1"] <= SAFE[3], \
                f"{sitio}/{pose}: x {b['x0']:.0f}-{b['x1']:.0f}, y {b['y0']:.0f}-{b['y1']:.0f}"
    assert n >= 16


@needs_node
def test_rojo_fuera_de_la_caja_de_tadeo_mas_24(lay):
    for sitio, rects in lay["rojo"].items():
        for pose in lay["sitios"][sitio]["poses"]:
            for c in lay["cajas"][sitio][pose]:
                for r in rects:
                    toca = r["x"] < c["x"] + c["w"] and c["x"] < r["x"] + r["w"] and r["y"] < c["y"] + c["h"] and c["y"] < r["y"] + r["h"]
                    assert not toca, f"rojo de {sitio} toca la caja de {pose}"


@needs_node
def test_comprobar_rojo_detecta_el_choque():
    out = km.layout_eval(
        'import { comprobarRojo, cajaTadeo } from "./kx/plantillas/layout.js";'
        'const c = cajaTadeo("tadeo", "decidido"); let falla = false;'
        'try { comprobarRojo([{ x: c.x + c.w - 10, y: c.y + 30, w: 40, h: 40 }], [{ sitio: "tadeo", pose: "decidido" }]); }'
        'catch (e) { falla = /24 px/.test(e.message); }'
        'process.stdout.write(JSON.stringify({ falla }));')
    assert out["falla"]


@needs_node
def test_pose_fuera_de_biblioteca_falla():
    out = km.layout_eval(
        'import { poseAprobada } from "./kx/plantillas/layout.js";'
        'let e1 = null; try { poseAprobada("bailando"); } catch (e) { e1 = e.message; }'
        'process.stdout.write(JSON.stringify({ e1, g: poseAprobada("grito"), d: poseAprobada("decidido") }));')
    assert out["e1"] and out["g"] == "asombro" and out["d"] == "decidido"


def test_solo_dos_transiciones_oficiales():
    src = (PLANT / "Plantillas.jsx").read_text(encoding="utf-8")
    exportadas = set(re.findall(r"export const (\w+) = \(\) =>", src))
    assert exportadas == {"BarridoTinta", "FlashPapel"}, exportadas
    assert set(km.TRANS.values()) | {"barrido"} == {"barrido", "flash"}


def test_tadeo_no_importa_debt():
    for f in (ROOT / "motion_graphics" / "src" / "kx" / "tadeo").glob("*.js*"):
        txt = f.read_text(encoding="utf-8")
        assert not re.search(r"\bDEBT\b", txt), f.name


def test_gate_montaje_en_verde():
    gate = json.loads((EVID / "gate.json").read_text(encoding="utf-8"))
    assert gate["fails"] == []
    assert all(gate["plantillas"][k] for k in km.PLANTILLAS), gate["plantillas"]
    assert gate["cta"]["dur"] > 0
    assert gate["palette"]["debt_max"] <= 0.08
    assert gate["palette"]["char_color_fraction"] <= 0.0005 and gate["palette"]["char_box_area_px"] > 0
    assert gate["safe_zone"]["dark_outside_safe_max"] == 0.0
    assert gate["bucle"]["mean_abs_diff"] <= gate["bucle"]["max"]


def test_props_commiteados_son_los_del_driver():
    """El manifest de la evidencia se reconstruye igual desde el guion y los
    tableros (si cambia el driver, hay que regenerar la evidencia)."""
    props = json.loads((EVID / "props.json").read_text(encoding="utf-8"))["manifest"]
    assert [s["kind"] for s in props["scenes"]] == [p["kind"] for p in km.PLAN_SOBREGIRO]
    assert props["scenes"][-1]["kind"] == "cierre" and props["scenes"][0]["kind"] == "hook"
