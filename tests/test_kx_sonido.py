"""Fase 5 (sonido): el máster, el ducking, los SFX y la transcripción del MP4.

Corren en CI sin ffmpeg ni node: comparan contra la evidencia commiteada en
misiones/evidencia/0001-fase5/ (el tramo 6-18 s del piloto, medido sobre el MP4
renderizado) y recalculan los beats desde el guion y el manifest commiteado.
"""
from __future__ import annotations

import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import kx_sonido as ks  # noqa: E402

EVID = ROOT / "misiones" / "evidencia" / "0001-fase5"
GUION = ROOT / "scripts" / "korex-sobregiro-cortesia.json"


def _j(name: str):
    return json.loads((EVID / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def rep():
    return _j("sound_report.json")


@pytest.fixture(scope="module")
def data():
    return json.loads(GUION.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def manifest():
    return _j("props.json")["manifest"]


def _norm(w: str) -> str:
    w = unicodedata.normalize("NFKD", w.lower())
    return re.sub(r"[^a-z0-9$]", "", "".join(c for c in w if not unicodedata.combining(c)))


def test_master_menos_14_lufs(rep):
    m = rep["master"]
    assert "mp4" in m["medido_en"], "el LUFS tiene que medirse sobre el MP4 final, no sobre la pasada"
    assert abs(m["lufs_integrado"] - (-14.0)) <= 1.0, m["lufs_integrado"]


def test_true_peak_bajo_menos_1_dbtp(rep):
    assert rep["master"]["true_peak_dbtp"] <= -1.0 + 0.2, rep["master"]["true_peak_dbtp"]


def test_ducking_la_musica_baja_bajo_la_voz(rep):
    d = rep["ducking"]
    assert d["ventanas_con_voz"] > 50 and d["ventanas_sin_voz"] > 5
    assert d["atenuacion_db_mediana"] > 0
    assert d["musica_sin_menos_con_db"] > 0
    assert (d["params"]["attack_ms"], d["params"]["release_ms"]) == (50, 300)  # STYLE §8


def test_sfx_solo_en_los_beats_del_guion(rep, data, manifest):
    """Cada cue del reporte sale de un beat recalculado desde el guion y el manifest:
    nada suena fuera de ellos, y el riser va 0,1-0,3 s antes del golpe."""
    t0, t1 = rep["tramo"]
    esperados = [c for b in ks.beats_en_tramo(ks.beats(data, manifest), t0, t1) for c in
                 [{**c, "beat": b["beat"], "momento": b["momento"]} for c in b["cues"]]]
    assert len(rep["sfx"]) == len(esperados) >= 2
    for got, exp in zip(sorted(rep["sfx"], key=lambda c: c["t_tramo_s"]), sorted(esperados, key=lambda c: c["t"])):
        assert (got["sfx"], got["beat"]) == (exp["sfx"], exp["beat"])
        assert abs(got["t_tramo_s"] - exp["t"]) < 0.01
    for b in {c["beat"] for c in rep["sfx"]}:
        r = next(c for c in rep["sfx"] if c["beat"] == b and c["rol"] == "anticipo")
        g = next(c for c in rep["sfx"] if c["beat"] == b and c["rol"] == "golpe")
        assert g["t_tramo_s"] == g["momento_tramo_s"]
        assert 0.1 <= g["momento_tramo_s"] - r["fin_tramo_s"] <= 0.3
    assert {c["sfx"] for c in rep["sfx"]} <= {"riser", "impact", "pop"}  # sin whoosh de corte


def test_los_beats_salen_del_guion(data, manifest):
    bs = {b["beat"]: b for b in ks.beats(data, manifest)}
    assert bs["giro"]["scene"] == next(i for i, t in enumerate(data["character_terms"]) if t.startswith("*"))
    h = data["motion"]["hero"]["scene"]
    assert bs["heroe"]["scene"] == h
    assert bs["heroe"]["momento"] == pytest.approx((manifest["scenes"][h]["from"] + ks.HERO_COUNT) / manifest["fps"], abs=1e-3)  # beats() redondea a 4 decimales


def test_sin_beats_no_suena_ningun_sfx(manifest):
    assert ks.beats({"character_terms": ["", ""], "motion": {}}, manifest) == []


def test_whisper_sobre_el_mp4_confirma_el_tramo(data):
    tr = _j("transcripcion.json")
    assert tr["fuente"].endswith(".mp4"), "Whisper tiene que oír el MP4 renderizado, no la voz bruta"
    assert tr["coincidencia"] >= 0.90 and tr["ok"]
    # recalculado desde las dos cadenas guardadas, no confiado al campo
    rn, hn = [_norm(w) for w in tr["referencia"].split()], [_norm(w) for w in tr["escuchado"].split()]
    sm = difflib.SequenceMatcher(a=rn, b=hn, autojunk=False)
    frac = sum(b.size for b in sm.get_matching_blocks()) / len(rn)
    assert frac >= 0.90, frac
    # y la referencia es texto real del guion, en orden
    script = [_norm(w) for w in data["script"].split()]
    n = len(rn)
    assert any(script[i:i + n] == rn for i in range(len(script) - n + 1)), "la referencia no es un tramo contiguo del guion"


def test_mezcla_completa_incluye_el_giro():
    """El tramo 6-18 solo contiene el héroe; la mezcla del vídeo entero (audio, sin render)
    lleva también el giro (`*` del guion, 21,4 s) y mantiene el máster."""
    r = _j("sound_report_completo.json")
    assert {c["beat"] for c in r["sfx"]} == {"heroe", "giro"}
    g = next(c for c in r["sfx"] if c["beat"] == "giro" and c["sfx"] == "impact")
    assert g["t_video_s"] == pytest.approx(21.4, abs=0.04)
    assert abs(r["master"]["lufs_integrado"] + 14.0) <= 1.0 and r["master"]["true_peak_dbtp"] <= -0.8


def test_los_sfx_no_tapan_la_voz(rep):
    """Medido sobre los stems en ventanas de 100 ms con voz: el SFX nunca pasa de -6 dB
    respecto a la voz (criterio de korex_motion: -6,9 dB en el piloto)."""
    assert rep["sfx_vs_voz"]["sfx_vs_voice_db_max"] <= -6.0, rep["sfx_vs_voz"]
    assert _j("sound_report_completo.json")["sfx_vs_voz"]["sfx_vs_voice_db_max"] <= -6.0


def test_duraciones_de_sfx_coinciden_con_la_sintesis():
    """SFX_DUR (que usa beats() sin numpy) tiene que ser la duración real de la síntesis."""
    pytest.importorskip("numpy")
    import korex_motion as km
    for name, d in ks.SFX_DUR.items():
        assert len(km._synth(name)) == int(d * ks.SR), name
