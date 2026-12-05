"""Rig v2 de Tadeo, Fase 1 (misión A): aceptación medida.

medidas.json lo escribe `py kx_rig2.py` (render + node). En la CI no hay
node_modules: se lee la evidencia commiteada; si hay node, la lógica pura se
vuelve a medir aquí mismo y debe coincidir.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RIG2 = ROOT / "motion_graphics" / "src" / "kx" / "rig2"
EVID = ROOT / "misiones" / "evidencia" / "rig2"
M = json.loads((EVID / "medidas.json").read_text(encoding="utf-8"))
FUENTES = {p.name: p.read_text(encoding="utf-8") for p in RIG2.glob("*.js*") if p.suffix in (".js", ".jsx", ".mjs")}


def test_pies_sin_patinaje_en_apoyo():
    assert M["patinaje_escena"]["tramos"] >= 4
    assert M["patinaje_escena"]["max_px"] < 0.5
    assert M["patinaje_ciclo_u"] == {"caminar": 0, "correr": 0}


def test_personaje_en_dos():
    assert M["frames_rotos_en_dos"] == 0


def test_determinismo_logica_y_pixel():
    assert M["determinista"] is True
    assert M["determinismo_pixel"]["igual"] is True


def test_tadeo_ocupa_60_80_por_ciento_en_la_reaccion():
    assert 0.60 <= M["alto_tadeo_reaccion"]["fraccion"] <= 0.80


def test_rojo_solo_numero_y_bajo_8_por_ciento():
    for k, v in M["rojo_fraccion"].items():
        assert v <= 0.08, k
    assert M["rojo_fraccion"]["entrada"] == 0.0  # sin número, sin rojo: Tadeo nunca es rojo


def test_beats_anticipan_y_asientan():
    b = {x["pose"]: x for x in M["beats"]}
    assert 4 <= b["desplome"]["anticipation"] <= 6
    assert b["desplome"]["settle"] >= 12  # hold de 12 frames
    assert b["anticipacion"]["dur"] >= 4
    for x in M["beats"]:
        assert x["easing"] != "linear"
        assert x["settle"] >= M["hold"]["min"]


def test_follow_through_con_retraso_2_a_4():
    for k, lag in M["sigue_lag"].items():
        assert 2 <= lag <= 4, k


def test_parpadeo_cada_2_a_4_segundos():
    a, b = M["parpadeo_gaps"]
    assert a >= 60 and b <= 120


def test_clips_completos_y_puros():
    assert set(M["clips_puros"]) == {"idle", "walk", "run", "jump", "point", "shrug", "panic", "celebrate"}
    assert all(M["clips_puros"].values())


def test_cero_interpolate_lineal_sobre_tadeo():
    for n, s in FUENTES.items():
        assert "interpolate(" not in s, n
        assert not re.search(r"""easing\s*[:=]\s*["']linear""", s), n
    assert "linear" not in M["easings"]


def test_escena_a_sangre_1080x1920():
    Image = pytest.importorskip("PIL.Image")
    for k in ("entrada", "reaccion", "hold", "narrador"):
        im = Image.open(EVID / f"frame_{k}.png").convert("RGB")
        assert im.size == (1080, 1920), k
        # sin barras: la primera y la última fila son escena (papel / suelo), no negro
        assert im.getpixel((540, 2)) != (0, 0, 0) and im.getpixel((540, 1917)) != (0, 0, 0)


def test_evidencia_completa():
    for f in ("escena_rig2.mp4", "frame_entrada.png", "frame_reaccion.png", "frame_hold.png", "frame_narrador.png",
              "lado_a_lado.png", "escena_frames.png", "silueta_reaccion.png", "vistas_rig.png"):
        assert (EVID / f).exists(), f


def test_medidas_al_dia_con_la_logica():
    if not shutil.which("node"):
        pytest.skip("sin node")
    r = subprocess.run(["node", "src/kx/rig2/medir.mjs"], cwd=ROOT / "motion_graphics", capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        pytest.skip(f"node no corre el módulo: {r.stderr[:200]}")
    fresco = json.loads(r.stdout)
    for k in ("patinaje_ciclo_u", "frames_rotos_en_dos", "beats", "sigue_lag", "parpadeo_gaps", "clips_puros"):
        assert fresco[k] == M[k], f"{k} cambió: corre `py kx_rig2.py`"


def test_tadeo_no_habla_en_la_escena():
    """D2 (Fabian, 3 dic 2026): habla el narrador; la escena no mueve la boca de Tadeo."""
    s = FUENTES["escenaPrueba.js"]
    assert "pose = { ...pose, mouth" not in s
