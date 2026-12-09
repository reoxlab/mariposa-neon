"""Pruebas numéricas, de estructura v1.1.1 y del archivo final para entrega."""

import hashlib
import json
import subprocess
from math import dist, e

import numpy as np
import pytest
from PIL import ImageChops, ImageDraw

from butterfly import N, S, VUELTA, lleva_radio, muestras, punto, radio, tono
from render import (
    ANCHO, ALTO, BG_RGB, CARD_START, CODE_LINES, CODE_SNIPPET, CODE_START,
    CONTRAST_START, FPS, RAIZ, SOURCE, TOTAL_FRAMES, VERDICT_START, VIDEO,
    WINE_RGB, _overlay_codigo, base, cuadros, frame, medidas, subscription,
)


def test_cierre():
    """Comprueba que los extremos distan menos de 1e-9 y ~1,06e-15 S."""
    puntos = muestras()
    datos = medidas(puntos)
    assert dist(puntos[0], puntos[-1]) <= 1e-9
    assert datos["cierre"] == pytest.approx(1.05556985e-15, abs=1e-16, rel=0)


def test_simetria():
    """Compara 101 ángulos con su reflexión en el eje y y verifica residuo máximo."""
    for i in range(101):
        theta = VUELTA * i / 100
        x, y = punto(theta)
        assert punto(VUELTA - theta) == pytest.approx((-x, y), abs=1e-9, rel=0)
    datos = medidas(muestras())
    assert datos["simetria"] == pytest.approx(5.7802456e-14, abs=1e-15, rel=0)


def test_radio_inicial():
    """Comprueba r(0) = e - 2 y coincidencia con r(12pi) = 0,718282."""
    assert radio(0) == pytest.approx(e - 2, abs=1e-12, rel=0)
    assert radio(0) == pytest.approx(0.718282, abs=1e-6, rel=0)
    assert radio(VUELTA) == pytest.approx(0.718282, abs=1e-6, rel=0)


def test_pasos_y_envergadura():
    """Comprueba los 1400 pasos y los límites medidos de |x| y |y| en unidades de S."""
    puntos = muestras()
    datos = medidas(puntos)
    assert N == len(puntos) - 1 == 1400
    assert len((RAIZ / "butterfly.py").read_text(encoding="utf-8").splitlines()) == 55
    assert datos["x"] == pytest.approx(2.904, abs=1e-3, rel=0)
    assert datos["y"] == pytest.approx(3.130, abs=1e-3, rel=0)
    for eje, limite in enumerate((datos["x"], datos["y"])):
        distancias = [abs(p[eje]) / S for p in puntos]
        assert all(d <= limite for d in distancias)
        assert limite in distancias


def test_tonos():
    """Comprueba que el tono HSV sea estrictamente creciente de 0 a 1."""
    tonos = [tono(i) for i in range(N + 1)]
    assert tonos == [i / N for i in range(N + 1)]
    assert tonos[0] == 0 and tonos[-1] == 1
    assert all(a < b for a, b in zip(tonos, tonos[1:]))


def test_radios():
    """Comprueba que los radios al origen corresponden exactamente a i % 7 == 0."""
    assert [i for i in range(N + 1) if lleva_radio(i)] == list(range(0, N + 1, 7))


def test_leyendas_y_textos_del_video(monkeypatch):
    """Audita todos los textos dibujados en los 1350 cuadros y la pastilla superior.

    Método documentado: limpia las cachés de base(), _overlay_codigo() y
    subscription() e intercepta ImageDraw.ImageDraw.text sobre la iteración
    completa de cuadros() para verificar:
    1) Ausencia total de textos prohibidos («Anees», «30 líneas», etc.).
    2) «Curva cerrada» solo aparece como parte de la frase breve del título del
       veredicto («Una sola fórmula. Curva cerrada.» en 36–38 s), nunca como
       tarjeta independiente.
    3) «Simulado con Python» se dibuja en la pastilla bajo la cabecera
       (y=132..184) y permanece idéntico píxel a píxel de 0 a 42 s, mientras la
       zona segura inferior (y >= 1660) queda limpia en color carbón BG_RGB.
    """
    base.cache_clear()
    _overlay_codigo.cache_clear()
    subscription.cache_clear()

    textos: list[str] = []
    dibujar_texto = ImageDraw.ImageDraw.text

    def registrar_texto(lienzo, posicion, texto, *args, **kwargs):
        """Registra texto dibujado por Pillow conservando el comportamiento original.

        Parámetros:
        - lienzo: instancia ImageDraw destino.
        - posicion: coordenadas (x, y) de dibujo.
        - texto: cadena Unicode pintada.
        Devuelve el resultado original de ImageDraw.ImageDraw.text.
        """
        textos.append(texto)
        return dibujar_texto(lienzo, posicion, texto, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", registrar_texto)

    eliminados = (
        "Anees", "Muhammad", "30 líneas", "31 líneas", "55 líneas",
        "El editor muestra", "Ala superior", "Ala inferior", "Lóbulo central",
        "θ ∈", "Distancia entre extremos", "Simetría:", "Envergadura:",
    )
    pastilla = (56, 132, 376, 184)
    zona_segura = (0, 1660, ANCHO, ALTO)
    pastilla_esperada = None

    total = 0
    for f, imagen in enumerate(cuadros()):
        segundo = f / FPS
        assert not any(frag in txt for txt in textos for frag in eliminados), (segundo, textos)

        if f == 0:
            assert "Simulado con Python" in textos
            pastilla_esperada = base().convert("RGB").crop(pastilla)

        # «Curva cerrada» solo puede aparecer en el título breve del veredicto (36–38 s).
        for txt in textos:
            if "Curva cerrada" in txt:
                assert VERDICT_START <= f < VERDICT_START + 2 * FPS, (segundo, txt)
                assert txt == "Una sola fórmula. Curva cerrada.", txt

        if f < CARD_START:
            assert ImageChops.difference(imagen.crop(pastilla), pastilla_esperada).getbbox() is None, segundo
            seguro = np.array(imagen.crop(zona_segura))
            assert np.all(seguro == np.array(BG_RGB, dtype=np.uint8)), segundo

        textos.clear()
        total += 1
    assert total == 1350


def test_video():
    """Comprueba con FFprobe el MP4 v1.1.1: 45,0 s, 1080×1920, 30 fps, H.264 + AAC y MD5."""
    assert VIDEO.is_file()
    assert VIDEO.name == "mariposa-neon-9x16-v111.mp4"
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

    resumen = VIDEO.with_suffix(".mp4.md5")
    assert resumen.is_file()
    digest = hashlib.md5(VIDEO.read_bytes()).hexdigest()
    assert resumen.read_text(encoding="utf-8").strip() == f"{digest}  {VIDEO.name}"


def test_estructura_esqueleto_maestro():
    """Comprueba t=0 en movimiento, código fijo 20–24 s (1–6 líneas) y tarjeta final 3 s."""
    f0 = frame(0)
    f1 = frame(1)
    assert f0.tobytes() != f1.tobytes()

    # El área de la mariposa en t=0 ya contiene trazos neón en movimiento (no fondo plano).
    zona_mariposa = np.array(f0.crop((100, 480, 980, 1320)))
    assert np.any(zona_mariposa != np.array(BG_RGB, dtype=np.uint8))

    # Fragmento de código real (1–6 líneas) presente solo en 20–24 s.
    assert CODE_START == 20 * FPS
    assert CONTRAST_START == 24 * FPS
    assert 1 <= len(CODE_LINES) <= 6
    for num_linea, texto in CODE_LINES:
        assert SOURCE[num_linea - 1] == texto
    assert any("exp(cos(theta))" in texto for texto in CODE_SNIPPET)

    encabezado_codigo = (36, 610, 1044, 678)
    esperado = np.array(_overlay_codigo().crop(encabezado_codigo))
    mascara = esperado[:, :, 3] == 255
    rgb_esperado = esperado[:, :, :3]
    for idx in (CODE_START, CODE_START + 60, CONTRAST_START - 1):
        region = np.array(frame(idx).crop(encabezado_codigo))
        assert np.allclose(region[mascara], rgb_esperado[mascara], atol=2)
    for idx in (0, FPS * 3, FPS * 10, CODE_START - 1, CONTRAST_START, VERDICT_START):
        region = np.array(frame(idx).crop(encabezado_codigo))
        assert not np.allclose(region[mascara], rgb_esperado[mascara], atol=5)

    # Tarjeta final vino #80001E a pantalla completa solo en los últimos 3 s (42–45 s).
    assert CARD_START == 42 * FPS
    assert TOTAL_FRAMES - CARD_START == 3 * FPS
    tarjeta_final = subscription()
    assert tarjeta_final.getpixel((0, 0)) == WINE_RGB
    assert tarjeta_final.getpixel((ANCHO - 1, ALTO - 1)) == WINE_RGB
    for idx in (CARD_START, CARD_START + 45, TOTAL_FRAMES - 1):
        assert frame(idx).tobytes() == tarjeta_final.tobytes()
    for idx in (0, FPS * 3, FPS * 10, CODE_START, CONTRAST_START, VERDICT_START, CARD_START - 1):
        actual = frame(idx)
        assert actual.tobytes() != tarjeta_final.tobytes()
        assert actual.getpixel((0, ALTO - 1)) == BG_RGB
