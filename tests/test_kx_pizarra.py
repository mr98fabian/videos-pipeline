"""Fase 3 (pizarra): determinismo, sincronía con words.json y el gate.

Corren en CI sin npm ni OpenCV: el motor de trazo es JS puro
(motion_graphics/src/kx/pizarra/trazo.mjs) y se ejecuta con `node` sobre los
props commiteados en misiones/evidencia/0001-fase3/. Si no hay node, se saltan.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import kx_pizarra as kp  # noqa: E402

EVID = ROOT / "misiones" / "evidencia" / "0001-fase3"
PROPS = EVID / "props.json"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")


def _props() -> dict:
    return json.loads(PROPS.read_text(encoding="utf-8"))


@needs_node
def test_determinismo_misma_semilla_mismo_hash():
    fails, info = kp.check_determinism(PROPS, _props()["seed"])
    assert not fails, fails
    # y es el mismo trazo que se renderizó y se auditó
    assert info["hash_run1"] == json.loads((EVID / "huella.json").read_text(encoding="utf-8"))["hash"]


@needs_node
def test_sincronia_cada_trazo_a_120ms_de_su_palabra():
    props = _props()
    fails, rows = kp.check_sync(props, kp.huella(PROPS))
    assert not fails, fails
    assert len(rows) == len(props["elements"])


def test_nada_se_dibuja_antes_de_ser_nombrado():
    props = _props()
    for el in props["elements"]:
        assert el["startMs"] == kp.cue_ms(props["words"], el["cue"]), el["id"]
    # la spec del driver y los props commiteados no se separan
    assert [e["id"] for e in props["elements"]] == [e["id"] for e in kp.SPEC]


def test_gesto_mito_x_verdad_en_orden():
    els = {e["id"]: e for e in _props()["elements"]}
    assert els["tache"]["kind"] == "x" and els["tache"]["ref"] == "mito" and els["tache"]["ink"] == "debt"
    assert els["mito"]["startMs"] < els["tache"]["startMs"] < els["verdad"]["startMs"]
    # el rojo es solo la X
    assert {e["id"] for e in els.values() if e["ink"] == "debt"} == {"tache"}


@needs_node
def test_ancho_variable_real():
    # Ratio = ancho mín/máx en el 60 % central. La X y el subrayado son rectas
    # largas a velocidad casi constante: no cuentan. Los textos cortos y rectos
    # («-$1», «×3») varían poco, como un marcador real: se exige la mediana.
    texto = sorted(w["ratio"] for w in kp.huella(PROPS)["width"] if w["id"] not in ("tache", "subraya"))
    assert texto[len(texto) // 2] < 0.8, texto
    assert max(texto) < 0.9, texto


def test_gate_fase1_en_verde():
    gate = json.loads((EVID / "gate.json").read_text(encoding="utf-8"))
    assert gate["fails"] == []
    assert gate["palette"]["debt_max"] <= 0.08
    assert gate["safe_zone"]["dark_outside_safe_max"] == 0.0
    assert all(r["ok"] for r in gate["sincronia"])
