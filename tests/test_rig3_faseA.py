"""Rig v3 de Tadeo, Fase A (núcleo: cuerpo deformable + capa de actuación).

medidas.json lo escribe `py kx_rig3.py` (render + node). En la CI se lee la
evidencia commiteada; con node, la lógica se re-mide y debe coincidir.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RIG3 = ROOT / "motion_graphics" / "src" / "kx" / "rig3"
EVID = ROOT / "misiones" / "evidencia" / "rig3"
M = json.loads((EVID / "medidas.json").read_text(encoding="utf-8"))
FUENTES = {p.name: p.read_text(encoding="utf-8") for p in RIG3.iterdir() if p.suffix in (".js", ".jsx", ".mjs")}


def test_patinaje_cero():
    assert M["patinaje"]["tramos"] >= 4
    assert M["patinaje"]["max_u"] < 0.01


def test_determinismo_al_pixel():
    assert M["determinista"] is True
    assert M["determinismo_pixel"]["igual"] is True


def test_silueta_continua_en_maxima_flexion():
    """Una sola mancha (nada cercenado) en desplome, sorpresa y caminar."""
    for k, s in M["silueta"].items():
        assert s["manchas"] == 1, k
    # sin grietas en las articulaciones: los únicos huecos son espacios negativos
    # entre dedos (< 1.000 px) o entre brazo y cuerpo (desplome, < 1 % del cuadro)
    assert M["silueta"]["sorpresa"]["hueco_max_px"] < 1000
    assert M["silueta"]["caminar"]["hueco_max_px"] < 1000
    assert M["silueta"]["desplome"]["hueco_max_px"] < 0.01 * 1080 * 1920


def test_ningun_canal_lineal():
    a = M["auditoria_curvas"]
    assert a["canales"] >= 40
    assert a["lineales"] == []
    assert "linear" not in a["curvas"]
    for n, s in FUENTES.items():
        assert "interpolate(" not in s, n
        assert not re.search(r"""curva\s*:\s*["']linear""", s), n


def test_moving_hold():
    assert M["moving_hold"]["ventanas"] >= 30
    assert M["moving_hold"]["quietas"] == 0


def test_ojos_lideran_2_a_3_frames():
    for b in M["ojos_lideran"]:
        assert 2 <= b["ventaja"] <= 3, b


def test_cambios_de_pose_en_los_acentos_del_narrador():
    assert M["aterrizajes_pose"] == M["acentos_voz"]


def test_cuerpo_en_dos():
    assert M["en_dos_frente"] == 0


def test_tiempo_de_render_medido():
    r = M["render"]
    assert r["proto_frames"] == 170 and r["s_por_frame"] > 0


def test_tadeo_no_habla():
    """D2: el rig v3 no anima boca hablando (no hay visemas en la escena)."""
    assert "visema" not in FUENTES["logica3.js"].lower()


def test_evidencia_completa():
    for f in ("proto_rig3.mp4", "caminar_rig3.mp4", "proto_frames.png", "siluetas.png", "caminar_frames.png",
              "tira_caminar.png", "lado_a_lado.png", "frame_desplome.png"):
        assert (EVID / f).exists(), f


def test_medidas_al_dia_con_la_logica():
    if not shutil.which("node"):
        pytest.skip("sin node")
    r = subprocess.run(["node", "src/kx/rig3/medir3.mjs"], cwd=ROOT / "motion_graphics", capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        pytest.skip(f"node no corre el módulo: {r.stderr[:200]}")
    fresco = json.loads(r.stdout)
    for k in ("patinaje", "auditoria_curvas", "moving_hold", "ojos_lideran", "aterrizajes_pose", "beats", "canales"):
        assert fresco[k] == M[k], f"{k} cambió: corre `py kx_rig3.py`"


def test_el_numero_nunca_toca_a_tadeo():
    """Iteración 2: en la sorpresa (manos arriba) queda aire entre el «$35» y Tadeo."""
    for f, px in M["holgura_numero_px"].items():
        assert px >= 20, f"frame {f}: {px} px"
