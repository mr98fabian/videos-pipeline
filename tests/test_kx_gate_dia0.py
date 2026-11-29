"""Fase 7 (gate Día 0): lógica pura de kx_gate_logica + la evidencia commiteada.

Sin numpy, ffmpeg, node ni Whisper (la CI solo instala pytest): la medición real se
comprueba contra `misiones/evidencia/0001-fase7/`.
"""
import json
from pathlib import Path

import pytest

import kx_gate_logica as L

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "misiones" / "evidencia" / "0001-fase7"


def test_umbrales_citan_fuentes_del_repo():
    f1 = json.loads((ROOT / "misiones/evidencia/0001-fase1/gate.json").read_text(encoding="utf-8"))["whisper"]
    # el margen sobre la deriva de Whisper medida en la Fase 1 es explícito y > 1
    assert L.DERIVA_MEDIANA_MAX_MS > f1["word_drift_ms_median"]
    assert L.DERIVA_P90_MAX_MS > f1["word_drift_ms_p90"]
    assert L.DURACION_MIN_S == 58.0 and L.ESTATICO_MAX_S == 5.0 and L.COBERTURA_MIN == 0.90


def test_duracion_y_flag_de_tramo():
    assert L.check_duracion(58.6)[0] == []
    f, _ = L.check_duracion(40.0)
    assert len(f) == 1 and "58" in f[0]
    assert L.check_duracion(40.0, tramo=True)[0] == []  # el tramo relaja SOLO la duración


def _caps(palabras, t0=0.0, paso=0.3):
    return [{"text": w, "startMs": int((t0 + i * paso) * 1000), "endMs": int((t0 + i * paso + 0.25) * 1000)}
            for i, w in enumerate(palabras)]


REF = [("Traes", 0.0), ("cinco", 0.3), ("dólares", 0.6), ("sobregiro", 0.9), ("treinta", 1.2), ("y", 1.5), ("cinco", 1.8)]


def test_palabras_oidas_numeros_y_compuestos():
    vocab = {L.norm(w) for w, _ in REF}
    caps = _caps(["Traes", "cinco", "dólares", "sobre", "giro", "35"])
    h = L.palabras_oidas(caps, vocab)
    assert [L.norm(x["text"]) for x in h] == ["traes", "cinco", "dolares", "sobregiro", "treinta", "y", "cinco"]


def test_sincronia_en_hora_pasa_y_retrasada_falla():
    caps = _caps(["Traes", "cinco", "dólares", "sobregiro", "treinta", "y", "cinco"], paso=0.3)
    ok = L.sincronia(REF, L.palabras_oidas(caps, {L.norm(w) for w, _ in REF}))
    f, info = L.check_sincronia(ok)
    assert f == [] and info["deriva_ms_mediana"] == 0
    tarde = [{**c, "startMs": c["startMs"] + 600} for c in caps]
    f, info = L.check_sincronia(L.sincronia(REF, L.palabras_oidas(tarde, {L.norm(w) for w, _ in REF})))
    assert len(f) == 2 and "mediana 600 ms" in f[0] and "+600" in f[0]  # mediana y p90, con el sesgo en el motivo


def test_cobertura_baja_falla():
    caps = _caps(["Traes", "cinco"])
    f, _ = L.check_sincronia(L.sincronia(REF, L.palabras_oidas(caps, set())))
    assert any("solo oye" in x for x in f)


def test_sin_tiempos_la_deriva_no_se_inventa():
    ref = [(w, None) for w, _ in REF]
    caps = _caps(["Traes", "cinco", "dólares", "sobregiro", "treinta", "y", "cinco"])
    f, info = L.check_sincronia(L.sincronia(ref, L.palabras_oidas(caps, set())))
    assert f == [] and "no medida" in info["deriva"] and "deriva_ms_mediana" not in info


def test_rachas_estaticas_con_ancla():
    # 0-1: igual; salto; 2-15: igual (7 s a 2 muestras/s); salto; deriva lenta que SÍ acumula
    xs = [0.0] * 2 + [10.0] * 14 + [20.0]
    r = L.rachas_estaticas(xs, lambda a, b: abs(a - b), eps=0.8)
    assert r == [(0.0, 1.0), (1.0, 7.0), (8.0, 0.5)]
    lenta = [i * 0.3 for i in range(20)]  # 0,3 por muestra: respecto al ancla supera 0,8 a la 3.ª
    assert max(d for _, d in L.rachas_estaticas(lenta, lambda a, b: abs(a - b), eps=0.8)) <= 2.0


def test_movimiento_falla_con_tramo_y_motivo():
    f, info = L.check_movimiento([(0.0, 4.0), (22.0, 7.0)])
    assert len(f) == 1 and "7.0 s" in f[0] and "t=22.0s" in f[0]
    assert info["racha_max_s"] == 7.0
    assert L.check_movimiento([(0.0, 5.0)])[0] == []  # exactamente 5 s no es «más de 5 s»


def test_sonido_lufs_true_peak_y_animatic():
    ok, _ = L.check_sonido(True, 58.6, 58.6, -14.4, -1.1, 0.99)
    assert ok == []
    f, _ = L.check_sonido(True, 58.6, 58.6, -20.6, -4.4, 0.99)
    assert len(f) == 1 and "-20.6" in f[0]
    f, _ = L.check_sonido(True, 58.6, 58.6, -14.0, -0.2, 0.99)
    assert len(f) == 1 and "true peak" in f[0]
    # animatic: el máster no aplica, pero la voz y el mux sí
    assert L.check_sonido(True, 59.2, 59.2, None, None, 0.98, animatic=True)[0] == []
    f, _ = L.check_sonido(True, 59.2, 59.2, None, None, 0.30, animatic=True)
    assert len(f) == 1 and "voz" in f[0]
    assert L.check_sonido(False, None, 58.0, None, None, 0.0)[0] == ["sin pista de audio"]
    f, _ = L.check_sonido(True, 40.0, 58.6, -14, -1.5, 0.99)
    assert any("mux roto" in x for x in f)


def test_veredicto_una_linea_por_fallo():
    code, lineas = L.veredicto({"color": ["rojo deuda 15%"], "bucle": [], "sonido": ["a", "b"]})
    assert code == 1 and lineas == ["[color] rojo deuda 15%", "[sonido] a", "[sonido] b"]
    assert L.veredicto({"color": []}) == (0, [])


def test_ruta_pose_prefiere_la_lamina_y_cae_a_la_variante(tmp_path):
    (tmp_path / "decidido.png").write_bytes(b"x")
    (tmp_path / "confundido_1.png").write_bytes(b"x")
    assert L.ruta_pose("decidido", tmp_path).name == "decidido.png"
    assert L.ruta_pose("confundido", tmp_path).name == "confundido_1.png"
    assert L.ruta_pose("asombro", tmp_path) is None


def test_las_cinco_laminas_aprobadas_existen_en_el_repo():
    carpeta = ROOT / "assets" / "kx_cast" / "tadeo"
    if not carpeta.exists():
        pytest.skip("assets/kx_cast no está en este checkout")
    assert [p for p in L.POSES_APROBADAS if L.ruta_pose(p, carpeta) is None] == []


# --- evidencia commiteada (se salta si aún no se generó) ---------------------------------
def _gate(nombre):
    p = EVID / nombre / "gate.json"
    if not p.exists():
        pytest.skip(f"sin evidencia {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def test_evidencia_animatic_solo_falla_por_la_tarjeta_estatica():
    g = _gate("animatic")
    assert g["modo"]["animatic"] and g["sincronia"]["ok"] and g["sonido"]["ok"] and g["color"]["ok"]
    assert [x.split("]")[0] for x in g["veredicto"]["fallos"]] == ["[movimiento"]  # hallazgo real, no del gate


def test_evidencia_f5_solo_falla_por_la_tarjeta_estatica():
    g = _gate("f5")
    assert g["sonido"]["ok"] and g["sincronia"]["ok"] and g["color"]["ok"] and g["bucle"]["ok"]
    assert [x.split("]")[0] for x in g["veredicto"]["fallos"]] == ["[movimiento"]
    assert g["movimiento"]["rachas_largas"][0]["desde_s"] == 22.0


def test_evidencia_rojo_color_dice_su_motivo():
    g = _gate("rojo_color")
    assert not g["veredicto"]["ok"]
    assert any("rojo deuda" in x and "8%" in x for x in g["veredicto"]["fallos"])
    assert g["sincronia"]["ok"]  # el fallo inyectado es solo de color


def test_evidencia_rojo_sync_dice_su_motivo():
    g = _gate("rojo_sync")
    assert not g["veredicto"]["ok"]
    assert any("fuera de sincronía" in x for x in g["veredicto"]["fallos"])
    assert g["color"]["ok"]
