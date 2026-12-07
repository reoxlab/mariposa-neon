"""Curva de Temple Fay y tortuga virtual para Pillow."""

from colorsys import hsv_to_rgb
from math import cos, exp, pi, sin

N = 1400
S = 60
VUELTA = 12 * pi


def radio(theta):
    """Devuelve el radio adimensional para theta en radianes."""
    return exp(cos(theta)) - 2 * cos(4 * theta) - sin(theta / 12)**5


def punto(theta):
    """Devuelve (x, y) en unidades de dibujo para theta en radianes."""
    r = S * radio(theta)
    return r * sin(theta), r * cos(theta)


def muestras():
    """Devuelve N + 1 puntos, incluidos ambos extremos de los N pasos."""
    return [punto(VUELTA * i / N) for i in range(N + 1)]


def tono(i):
    """Devuelve el tono HSV del paso i, entre 0 y 1 inclusive."""
    return i / N


def lleva_radio(i):
    """Indica si el paso i lleva radio y punto, incluido el paso cero."""
    return i % 7 == 0


class Tortuga:
    """Traza en coordenadas de píxel sobre un lienzo de Pillow."""

    def __init__(self, lienzo, centro, inicio):
        """Guarda lienzo RGBA, centro e inicio en píxeles. Devuelve None."""
        self.lienzo = lienzo
        self.centro = centro
        self.posicion = inicio

    def avanzar(self, i, destino):
        """Dibuja el paso i hacia destino en píxeles. Devuelve None."""
        rgb = tuple(round(255 * c) for c in hsv_to_rgb(tono(i), 1, 1))
        if lleva_radio(i):
            self.lienzo.line((self.centro, destino), fill=(*rgb, 34))
        self.lienzo.line((self.posicion, destino), fill=(*rgb, 255), width=3)
        if lleva_radio(i):
            x, y = map(round, destino)
            self.lienzo.ellipse((x-2, y-2, x+2, y+2), fill=(*rgb, 255))
        self.posicion = destino
