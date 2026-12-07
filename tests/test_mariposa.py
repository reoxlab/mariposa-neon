"""Pruebas numéricas del trazado y del archivo para entrega."""

import json
import subprocess
from math import dist, e

import pytest

from butterfly import N, S, VUELTA, lleva_radio, muestras, punto, radio, tono
from render import VIDEO, medidas


def test_cierre():
    """Comprueba que los extremos distan menos de 1e-9 unidades de dibujo."""
    puntos = muestras()
    assert dist(puntos[0], puntos[-1]) <= 1e-9


def test_simetria():
    """Compara una malla de 101 ángulos con su reflexión en el eje y."""
    for i in range(101):
        theta = VUELTA * i / 100
        x, y = punto(theta)
        assert punto(VUELTA-theta) == pytest.approx((-x, y), abs=1e-9, rel=0)


def test_radio_inicial():
    """Comprueba el radio inicial adimensional con tolerancia absoluta."""
    assert radio(0) == pytest.approx(e-2, abs=1e-12, rel=0)


def test_pasos_y_envergadura():
    """Comprueba los 1400 pasos y los extremos medidos en unidades de S."""
    puntos = muestras()
    datos = medidas(puntos)
    assert N == len(puntos)-1 == 1400
    for eje, limite in enumerate((datos["x"], datos["y"])):
        distancias = [abs(p[eje])/S for p in puntos]
        assert all(d <= limite for d in distancias)
        assert limite in distancias


def test_tonos():
    """Comprueba la secuencia HSV completa, con ambos extremos incluidos."""
    tonos = [tono(i) for i in range(N+1)]
    assert tonos == [i/N for i in range(N+1)]
    assert tonos[0] == 0 and tonos[-1] == 1
    assert all(a < b for a, b in zip(tonos, tonos[1:]))


def test_radios():
    """Comprueba que solo los múltiplos de siete llevan radio y punto."""
    assert [i for i in range(N+1) if lleva_radio(i)] == list(range(0, N+1, 7))


def test_video():
    """Comprueba con FFprobe duración, dimensiones, cuadros y pistas."""
    assert VIDEO.is_file()
    informe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(VIDEO),
    ]))
    assert float(informe["format"]["duration"]) == 45.0
    video, audio = informe["streams"]
    assert (video["width"], video["height"]) == (1080, 1920)
    assert video["avg_frame_rate"] == "30/1"
    assert int(video["nb_frames"]) == 1350
    assert video["codec_name"] == "h264"
    assert audio["codec_name"] == "aac"
    assert float(audio["duration"]) == 45.0
