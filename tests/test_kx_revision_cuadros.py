"""Revisión cuadro por cuadro (29 nov 2026, auditoría del piloto, correcciones C1-C3).

Tres chequeos nuevos del gate Día 0, cada uno con su caso que falla y su caso que pasa:
  cuenta    la matemática de la pizarra cierra con los números del guion (antes de renderizar);
  karaoke   en cada cuadro, la franja del karaoke y su texto no son del mismo tono;
  marcador  la punta del rotulador no se teletransporta entre cuadros consecutivos.
Y la evidencia commiteada del re-render del piloto los pasa los tres.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

import kx_gate_logica as L
import kx_pizarra as kp

ROOT = Path(__file__).resolve().parents[1]
GUION = json.loads((ROOT / "scripts" / "korex-sobregiro-cortesia.json").read_text(encoding="utf-8"))
F8 = ROOT / "misiones" / "evidencia" / "0001-fase8"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")


def _spec(**cambios) -> list[dict]:
    return [{**e, **({"text": cambios[e["id"]]} if e["id"] in cambios else {})} for e in kp.SPEC]


# ---------------------------------------------------------------- cuenta (C1)
def test_la_pizarra_del_piloto_cierra_con_el_guion():
    assert kp.check_cuenta(kp.SPEC, GUION["script"]) == []
    assert [e["text"] for e in kp.SPEC if "$" in e.get("text", "")] == ["-$1", "-$35", "=-$36"]


def test_el_cargo_con_signo_mas_no_cierra():
    """El bug real de la Fase 8: «+$35» (−1 + 35 = +34, no −36)."""
    f = kp.check_cuenta(_spec(cargo="+$35"), GUION["script"])
    assert any("«+$35» (cargo) no cuadra" in x and "«-$35»" in x for x in f), f
    assert any("no cierra" in x and "+$34" in x for x in f), f


def test_un_monto_sin_signo_falla():
    assert any("no lleva signo" in x for x in kp.check_cuenta(_spec(cargo="$35")))


def test_una_cifra_que_el_guion_no_dice_falla():
    texto = GUION["script"].replace("treinta y cinco", "cuarenta")
    assert any("treinta y cinco dolares" in x for x in kp.check_cuenta(kp.SPEC, texto))


def _words_del_manifest() -> list[list]:
    caps = json.loads((F8 / "montaje" / "props.json").read_text(encoding="utf-8"))["manifest"]["captions"]
    return [[c["startMs"] / 1000, c["endMs"] / 1000, c["text"].strip()] for c in caps]


def test_la_cuenta_corre_antes_de_renderizar_en_el_montaje(monkeypatch):
    pytest.importorskip("numpy")  # kx_montaje → korex_motion; la CI solo instala pytest
    import kx_montaje
    words = _words_del_manifest()
    kx_montaje.build_manifest(GUION, words, "v.wav", kx_montaje.PLAN_SOBREGIRO)  # la buena pasa
    monkeypatch.setattr(kp, "SPEC", _spec(cargo="+$35"))
    with pytest.raises(ValueError, match="no cuadra con el guion"):
        kx_montaje.build_manifest(GUION, words, "v.wav", kx_montaje.PLAN_SOBREGIRO)


# ---------------------------------------------------------------- karaoke (C2)
def test_karaoke_del_mismo_tono_falla_con_segundo_y_cuadro():
    n = 12  # letras de la página
    ok = [(f, n * L.PX_LETRA, n) for f in range(650, 660)]
    giro = [(f, 0.0, n) for f in range(660, 663)]  # INK sobre INK
    f, info = L.check_contraste(ok + giro + [(663, n * L.PX_LETRA, n)], 30.0)
    assert len(f) == 1 and "22.00-22.10 s" in f[0] and "cuadros 660-662" in f[0], f
    assert info["cuadros_ilegibles"] == 3 and info["peor"]["cuadro"] == 660


def test_karaoke_con_solo_la_palabra_activa_tambien_falla():
    """El chip de la palabra activa se veía en el Giro; el resto de la página no."""
    assert L.check_contraste([(700, 0.3 * 12 * L.PX_LETRA, 12)], 30.0)[0]


def test_karaoke_legible_pasa():
    assert L.check_contraste([(f, 0.9 * 10 * L.PX_LETRA, 10) for f in range(30)], 30.0)[0] == []


# ---------------------------------------------------------------- marcador (C3)
def test_marcador_que_salta_falla_con_el_segundo():
    pista = [(300, {"x": 100, "y": 300, "a": 1}), (301, {"x": 600, "y": 300, "a": 1})]
    f, _ = L.check_marcador([pista], 30.0, 160)
    assert len(f) == 1 and "500 px" in f[0] and "10.03 s" in f[0], f


def test_marcador_que_aparece_opaco_es_teletransporte():
    f, _ = L.check_marcador([[(10, None), (11, {"x": 5, "y": 5, "a": 1.0})]], 30.0, 160)
    assert f and "aparece de golpe" in f[0]
    f, _ = L.check_marcador([[(10, {"x": 5, "y": 5, "a": 1.0}), (11, None)]], 30.0, 160)
    assert f and "desaparece de golpe" in f[0]


def test_marcador_que_entra_fundido_pasa():
    pista = [(10, None), (11, {"x": 5, "y": 5, "a": 0.1}), (12, {"x": 20, "y": 9, "a": 0.5}),
             (13, {"x": 30, "y": 12, "a": 1}), (14, {"x": 30, "y": 12, "a": 0.2}), (15, None)]
    assert L.check_marcador([pista], 30.0, 160)[0] == []


@needs_node
def test_el_motor_nunca_teletransporta_el_marcador():
    """markerAt real, cuadro a cuadro, sobre los tableros del piloto re-renderizado."""
    pytest.importorskip("numpy")  # kx_gate mide vídeo con numpy; la CI solo instala pytest
    import kx_gate
    if not (ROOT / "motion_graphics" / "src" / "kx" / "pizarra" / "trazo.mjs").exists():
        pytest.skip("sin el motor")
    r = subprocess.run(["node", "--version"], capture_output=True, text=True)
    assert r.returncode == 0
    f, info = kx_gate.check_marcador(F8 / "montaje" / "props.json")
    assert f == [], f
    assert info["escenas"] >= 1 and info["peor_salto_px"] <= info["max_px_cuadro"]


# ---------------------------------------------------------------- evidencia del re-render
def test_gate_del_rerender_verde_con_los_tres_chequeos():
    g = json.loads((F8 / "gate" / "gate.json").read_text(encoding="utf-8"))
    for k in ("karaoke", "marcador", "cuenta"):
        assert g[k]["ok"], (k, g[k])
    assert g["karaoke"]["cuadros"] > 1500 and g["karaoke"]["cuadros_ilegibles"] == 0
    assert g["marcador"]["escenas"] >= 1
    assert g["cuenta"]["cifras"] == ["-$1", "-$35", "=-$36"]  # el tablero 2 no lleva cifras
    assert g["veredicto"]["ok"] and g["veredicto"]["exit"] == 0
