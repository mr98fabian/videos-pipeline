"""Rig v3 de Tadeo, Fase C (cine): mundo por capas, cámara 2.5D, acabado y sonido."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "misiones" / "evidencia" / "rig3"
C = json.loads((EVID / "medidas.json").read_text(encoding="utf-8"))["fase_c"]
RIG3 = ROOT / "motion_graphics" / "src" / "kx" / "rig3"
MUNDO = (ROOT / "kx_mundo.py").read_text(encoding="utf-8")


def test_capas_del_mundo_commiteadas_y_licencia_anotada():
    for n in ("fondo", "medio", "frente"):
        assert (ROOT / "assets" / "kx_sets" / "rig3" / f"{n}.png").exists(), n
    assert "apache-2.0" in MUNDO and "FLUX.1-schnell" in MUNDO
    assert re.search(r'"seed":\s*\d+', MUNDO), "cada capa lleva semilla fija"


def test_hash_de_pixel_identico():
    assert C["hash"]["igual"] is True


def test_rojo_solo_el_numero_bajo_8_por_ciento():
    assert C["rojo"]["entrada"] == 0.0 and C["rojo"]["giro"] == 0.0
    assert all(v <= 0.08 for v in C["rojo"].values())


def test_el_numero_nunca_toca_a_tadeo_con_la_camara():
    for f, px in C["holgura_numero_px"].items():
        assert px >= 20, f"frame {f}: {px} px"


def test_tadeo_60_80_en_la_reaccion():
    assert 0.6 <= C["alto_tadeo_sorpresa"] <= 0.8


def test_sonido_en_los_acentos_y_master_de_la_casa():
    ev = C["sonido"]["eventos"]
    golpes = {e["f"] for e in ev if e["tipo"] == "impact"}
    assert {110, 144} <= golpes                      # los aterrizajes de pose sobre la voz
    assert any(e["tipo"] == "whoosh" for e in ev)
    ws = sorted(e["f"] for e in ev if e["tipo"] == "whoosh")
    assert all(b - a >= 10 for a, b in zip(ws, ws[1:]))   # no tic
    m = C["sonido"]["master"]
    assert abs(m["lufs_integrado"] + 14) <= 1.0 and m["true_peak_dbtp"] <= -1.0


def test_camara_y_acabado_en_codigo():
    cam = (RIG3 / "camara3.js").read_text(encoding="utf-8")
    cine = (RIG3 / "Cine3.jsx").read_text(encoding="utf-8")
    assert "push" in cam and "sacudida" in cam and "capas" in cam
    assert "FilmGrain" in cine and "BoilRig" in cine and "fantasmasCine" in cine
    assert "interpolate(" not in cam + cine


def test_evidencia_fase_c():
    for f in ("cine_rig3.mp4", "cine_frames.png", "lado_a_lado.png"):
        assert (EVID / "fase_c" / f).exists(), f
