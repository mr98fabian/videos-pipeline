"""Rig v3 de Tadeo, Fase B: biblioteca, correctivos, bucle correctivo, clips y escena completa."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RIG3 = ROOT / "motion_graphics" / "src" / "kx" / "rig3"
EVID = ROOT / "misiones" / "evidencia" / "rig3"
M = json.loads((EVID / "medidas.json").read_text(encoding="utf-8"))
B = M["fase_b"]
POSES = json.loads((RIG3 / "poses3.json").read_text(encoding="utf-8"))["poses"]
CORR = json.loads((RIG3 / "correctivos.json").read_text(encoding="utf-8"))["correctivos"]
SWAPS = json.loads((RIG3 / "swaps.json").read_text(encoding="utf-8"))["swaps"]


def test_biblioteca_de_15_a_25_poses_como_datos():
    assert 15 <= len(POSES) <= 25
    claves = {"id", "expr", "mirada", "raiz", "lomo", "pecho", "squash", "cabeza", "brazos", "piernas", "cola", "orejas"}
    for k, p in POSES.items():
        assert claves <= set(p), k
        assert len(p["cola"]["deltas"]) == 4, k
    assert {"desplome", "aplastado", "panico"} <= {k for k, p in POSES.items() if p.get("especial")}


def test_cada_pose_de_la_biblioteca_es_una_mancha_en_silueta():
    assert len(B["biblioteca_manchas"]) == len(POSES)
    assert set(B["biblioteca_manchas"].values()) == {1}


def test_ninguna_articulacion_colapsa():
    """Radio de curvatura del tubo en la articulación ≥ su medio grosor, en las 20 poses y en todos los frames de los 8 clips."""
    for k, v in B["biblioteca"].items():
        assert v["ratio"] >= 1.0, k
    for k, v in B["clips"].items():
        assert v["ratio_min"] >= 1.0, k


def test_correctivos_se_activan_solos_por_rango():
    ids = {c["id"] for c in CORR}
    assert ids == {"codo_cerrado", "rodilla_cerrada", "hombro_alzado"}
    activados = {c for v in B["biblioteca"].values() for c in v["correctivos"]}
    assert activados == ids
    assert B["biblioteca"]["neutro"]["correctivos"] == []


def test_swap_correctivo_reskineado_sin_salto():
    assert "torso_retrazado" in SWAPS
    assert B["swap_diferencia"] < 0.01


def test_clips_completos_con_cadencia_mixta():
    assert set(B["clips"]) == {"idle", "caminar", "correr", "saltar", "senalar", "encogerse", "panico", "celebrar"}
    assert B["clips"]["correr"]["frames_repetidos"] == 0        # en uno
    assert B["clips"]["caminar"]["frames_repetidos"] >= 20       # en dos
    assert B["clips"]["saltar"]["squash_min"] < 0.85             # aterriza aplastando


def test_escena_completa():
    e = B["escena"]
    assert e["patinaje_px"] < 0.01
    assert e["moving_hold_quietas"] == 0
    assert e["aterrizajes"] == e["acentos"]
    assert e["determinista"] and B["hash_escena"]["igual"]
    for k, s in B["silueta_escena"].items():
        assert s["manchas"] == 1, k
        assert 0.6 <= B["silueta_escena"]["sorpresa"]["alto_fraccion"] <= 0.8


def test_evidencia_fase_b():
    for f in ("escena_rig3.mp4", "clips_rig3.mp4", "biblioteca.png", "escena_frames.png", "clips_frames.png",
              "lado_a_lado.png", "swap_correctivo.png"):
        assert (EVID / "fase_b" / f).exists(), f
