"""Fase 6 (animatic): piezas puras de kx_animatic + la evidencia commiteada.

Sin numpy, ffmpeg ni node (la CI solo instala pytest): el render y la medición se
comprueban contra `misiones/evidencia/0001-fase6/` (sync.json, tiempos.json).
"""
import json
import re
from pathlib import Path

import pytest

import kx_animatic as ka

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "misiones" / "evidencia" / "0001-fase6"
MS = 1000 / ka.FPS


def test_frame_de_entrada_es_el_ceil_del_karaoke():
    # KxCaptions enciende la palabra cuando frame/fps·1000 >= startMs
    assert ka.frame_de_entrada(0.0) == 0
    assert ka.frame_de_entrada(1 / 30) == 1  # exacto: sin error de coma flotante
    assert ka.frame_de_entrada(0.0334) == 2
    assert ka.frame_de_entrada(2.0) == 60


def test_retraso_de_muestreo():
    assert [ka.retraso_muestreo(f, 2) for f in range(5)] == [0, 1, 0, 1, 0]
    assert [ka.retraso_muestreo(f, 3) for f in range(4)] == [0, 2, 1, 0]
    assert ka.retraso_muestreo(7, 1) == 0


def test_peor_caso_del_karaoke_cabe_en_el_umbral():
    # ceil (≤1 frame) + muestreo (≤ NTH−1) + alineación ±1 frame (empate de muestreo)
    peor = MS + (ka.NTH - 1) * MS + MS
    assert peor <= ka.DELTA_MAX_MS
    # y con un frame más de muestreo ya no cabría: NTH = 2 es el máximo que cumple
    assert MS + ka.NTH * MS + MS > ka.DELTA_MAX_MS


def test_resumen():
    r = ka.resumen([0, -30, 95, 10])
    assert r["ok"] and r["max_ms"] == 95 and r["fuera"] == 0
    r = ka.resumen([0, 121])
    assert not r["ok"] and r["fuera"] == 1
    assert ka.resumen([])["ok"] is False


def test_manifest_sha1_ignora_el_orden_de_claves_y_ve_cambios():
    a = {"fps": 30, "scenes": [{"i": 0, "from": 0}]}
    b = {"scenes": [{"from": 0, "i": 0}], "fps": 30}
    assert ka.manifest_sha1(a) == ka.manifest_sha1(b)
    assert ka.manifest_sha1(a) != ka.manifest_sha1({"fps": 30, "scenes": [{"i": 0, "from": 1}]})


def test_animatic_es_prop_aparte_y_solo_quita_grano_y_audio():
    src = (ROOT / "motion_graphics" / "src" / "kx" / "KxVideo.jsx").read_text(encoding="utf-8")
    assert "({ manifest: m, animatic = false })" in src
    usos = [ln.strip() for ln in src.splitlines() if "animatic" in ln and not ln.strip().startswith("//")]
    assert len(usos) == 3, usos  # firma + <Audio> + <FilmGrain>
    assert any("<Audio" in u for u in usos) and any("<FilmGrain" in u for u in usos)


def test_kx_montaje_expone_el_modo():
    src = (ROOT / "kx_montaje.py").read_text(encoding="utf-8")
    for flag in ("--animatic", "--con-final", "--final", "--whisper", "--control"):
        assert f'"{flag}"' in src
    # el manifest del animatic sale de la misma build_manifest que el final
    assert re.search(r"m = build_manifest\(.*\)\n    if a\.animatic:\n        return animatic\(a, m,", src)


def test_huella_src_cambia_con_el_codigo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.jsx").write_text("x")
    (tmp_path / "package.json").write_text("{}")
    h1 = ka.huella_src(tmp_path)
    (tmp_path / "src" / "a.jsx").write_text("y")
    assert ka.huella_src(tmp_path) != h1


@pytest.mark.skipif(not (EVID / "sync.json").exists(), reason="sin evidencia de la Fase 6")
def test_evidencia_sync():
    s = json.loads((EVID / "sync.json").read_text(encoding="utf-8"))
    assert s["fails"] == []
    assert s["final"]["manifest_sha1"] == s["manifest_sha1"]
    assert s["audio"]["ok"] and s["audio"]["n"] >= 170 and s["audio"]["max_ms"] <= ka.DELTA_MAX_MS
    for k in ("karaoke", "cortes"):
        assert s["imagen"][k]["ok"] and s["imagen"][k]["max_ms"] <= ka.DELTA_MAX_MS
    assert s["control_negativo"]["detecta"] is True


@pytest.mark.skipif(not (EVID / "tiempos.json").exists(), reason="sin evidencia de la Fase 6")
def test_evidencia_tiempos():
    t = json.loads((EVID / "tiempos.json").read_text(encoding="utf-8"))
    assert t["final"]["render_s"] / t["animatic"]["total_s"] >= 10
    assert t["ok"] is True
