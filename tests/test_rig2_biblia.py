"""Biblia de Tadeo, rig v2 (misión A, Fase 0).

Los catálogos son DATOS (motion_graphics/src/kx/rig2/biblia.json): se validan
sin node. La hoja de contacto commiteada prueba que cada pose se lee en
silueta negra sólida.
"""
import json
import math
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KX = ROOT / "motion_graphics" / "src" / "kx"
BIBLIA = json.loads((KX / "rig2" / "biblia.json").read_text(encoding="utf-8"))
LIB = json.loads((KX / "tadeo" / "biblioteca.json").read_text(encoding="utf-8"))
PARTES = (KX / "tadeo" / "partes.jsx").read_text(encoding="utf-8")
HOJA = ROOT / "misiones" / "evidencia" / "rig2" / "hoja_biblia.png"

EXPRESIONES = set(BIBLIA["expresiones_v1"]) | set(BIBLIA["expresiones_nuevas"])
VISEMAS = {"reposo", "cerrada", "MBP", "FV", "abierta", "O", "sonrisa", "susto", "esfuerzo"}
CLAVES_POSE = {"id", "root", "torsoSquash", "head", "armL", "armR", "legL", "legR", "tail", "ears", "expression", "mouth"}


def test_tamano_de_los_catalogos():
    assert len(EXPRESIONES) == 12
    assert set(BIBLIA["visemas"]) == VISEMAS
    assert len(BIBLIA["manos"]) == 8
    assert len(BIBLIA["pies"]) == 6
    assert len(BIBLIA["poses"]) == 10


def test_expresiones_v1_son_las_del_rig_actual():
    assert set(BIBLIA["expresiones_v1"]) == set(LIB["definiciones"]["EXPRESIONES"])
    campos = set(next(iter(LIB["definiciones"]["EXPRESIONES"].values())))
    for e in BIBLIA["expresiones_nuevas"].values():
        assert set(e) == campos


def _bloque(nombre):
    m = re.search(rf"const {nombre} = \{{(.*?)\n\}};", PARTES, re.S)
    assert m, nombre
    return set(re.findall(r"^\s+(\w+):", m.group(1), re.M))


def test_cada_swap_existe_en_el_dibujo():
    guantes = _bloque("FORMAS") | {"abierta"}
    for k, m in BIBLIA["manos"].items():
        assert m["guante"] in guantes, k
    abiertas = set(re.search(r"const ABIERTAS = new Set\(\[(.*?)\]\)", PARTES).group(1).replace('"', "").replace(" ", "").split(","))
    bocas = _bloque("BOCAS") | abiertas | {"o"}
    for k, v in BIBLIA["visemas"].items():
        assert v["boca"] in bocas, k
    for e in BIBLIA["expresiones_nuevas"].values():
        assert e["boca"] in bocas


def test_poses_son_datos_completos_y_referencian_catalogos():
    for k, p in BIBLIA["poses"].items():
        assert CLAVES_POSE <= set(p), k
        assert p["id"] == k
        assert p["expression"] in EXPRESIONES, k
        assert p["mouth"] is None or p["mouth"] in VISEMAS, k
        assert p["head"]["view"] in BIBLIA["vistas"], k
        for a in ("armL", "armR"):
            assert p[a]["handSwap"] in BIBLIA["manos"], (k, a)
        for g in ("legL", "legR"):
            assert p[g]["footSwap"] in BIBLIA["pies"], (k, g)
        for c in ("tail", "ears"):
            sp = p[c]["spring"]
            assert 0 < sp["k"] < 1 and 0 < sp["d"] < 1 and 2 <= sp["lag"] <= 4, (k, c)


def test_miembros_alcanzan_su_objetivo():
    """Ninguna mano ni pie pide más de ×1,35 el largo del miembro (manguera)."""
    rig = LIB["rig"]
    for k, p in BIBLIA["poses"].items():
        sy = min(1.15, max(0.85, p["torsoSquash"]))
        for lado, s in (("L", -1), ("R", 1)):
            h = (s * rig["hombro"][0], rig["hombro"][1] * sy)
            t = p[f"arm{lado}"]["target"]
            assert math.dist(h, t) <= rig["brazo"]["max"] * rig["brazo"]["largo"], (k, lado)
            c = (s * rig["cadera"][0], rig["cadera"][1] * sy)
            t = p[f"leg{lado}"]["target"]
            assert math.dist(c, t) <= 1.35 * rig["pierna"]["largo"], (k, lado, "pierna")


def test_rojo_nunca_sobre_tadeo():
    assert "DEBT" not in PARTES and "C8102E" not in PARTES.upper()


def test_siluetas_se_leen_en_negro_solido():
    Image = pytest.importorskip("PIL.Image")
    im = Image.open(HOJA).convert("L")
    assert im.size == (1200, 2150)
    # celdas de silueta (coordenadas de Hoja.jsx a escala 1/2)
    for i in range(10):
        cx = (250 + (i % 5) * 475) // 2
        pies = (2100 + (i // 5) * 880 + 410) // 2
        caja = im.crop((cx - 80, pies - 160, cx + 80, pies))
        px = caja.tobytes()
        negro = sum(v < 60 for v in px) / len(px)
        assert negro > 0.3, f"silueta {i} poco legible: {negro:.2f}"
