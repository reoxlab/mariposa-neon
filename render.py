"""Renderiza el vídeo vertical v1.1.1 (esqueleto maestro) y su música CC0."""

import hashlib
import math
import os
import random
import subprocess
import tempfile
import wave
from functools import lru_cache
from math import dist, pi
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from butterfly import N, S, Tortuga, VUELTA, muestras, radio

RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "video" / "mariposa-neon-9x16-v111.mp4"
ANCHO, ALTO, FPS, DURACION = 1080, 1920, 30, 45
TOTAL_FRAMES = FPS * DURACION

# Límites temporales en fotogramas del esqueleto maestro (45,0 s a 30 fps).
HOOK_START = 0
REF_START = 3 * FPS
CHANGE_START = 10 * FPS
CODE_START = 20 * FPS
CONTRAST_START = 24 * FPS
VERDICT_START = 36 * FPS
CARD_START = 42 * FPS

# Paleta oficial de marca Reox Lab (§2.3).
BG, WINE, GOLD = "#131315", "#80001E", "#CCA757"
WHITE, MUTED, PINK = "#faf4e9", "#c6bcb9", "#f19baa"
BG_RGB = (19, 19, 21)
WINE_RGB = (128, 0, 30)
GOLD_RGB = (204, 167, 87)

CENTRO = (540, 1015)
CENTRO_VEREDICTO = (540, 860)

SOURCE = (RAIZ / "butterfly.py").read_text(encoding="utf-8").splitlines()


def _extraer_lineas_codigo() -> list[tuple[int, str]]:
    """Extrae 5 líneas reales y sin recortar de radio() y punto() en butterfly.py.

    No recibe parámetros. Busca las líneas clave exactas de la definición de
    la curva polar y su proyección cartesiana para mostrarlas en 20–24 s.
    Devuelve una lista de tuplas (número_línea, texto_original).
    """
    objetivos = (
        "def radio(theta):",
        "    return exp(cos(theta)) - 2 * cos(4 * theta) - sin(theta / 12)**5",
        "def punto(theta):",
        "    r = S * radio(theta)",
        "    return r * sin(theta), r * cos(theta)",
    )
    seleccion: list[tuple[int, str]] = []
    for objetivo in objetivos:
        for numero, linea in enumerate(SOURCE, start=1):
            if linea == objetivo:
                seleccion.append((numero, linea))
                break
        else:
            raise ValueError(f"No se encontró la línea esperada en butterfly.py: {objetivo!r}")
    return seleccion


CODE_LINES = _extraer_lineas_codigo()
CODE_SNIPPET = [texto for _, texto in CODE_LINES]


def medidas(puntos: list[tuple[float, float]]) -> dict[str, float]:
    """Devuelve extensión, residuos y radios medidos para las muestras dadas.

    Parámetros:
    - puntos: lista ordenada de N + 1 pares (x, y) en unidades de dibujo.
    Devuelve un diccionario con máximos |x|/S y |y|/S, residuo de cierre,
    residuo máximo de simetría respecto al eje y, radio inicial y radio final.
    """
    inversos = puntos[::-1]
    return {
        "x": max(abs(x) for x, _ in puntos) / S,
        "y": max(abs(y) for _, y in puntos) / S,
        "cierre": dist(puntos[0], puntos[-1]) / S,
        "simetria": max(dist((-x, y), p) for (x, y), p in zip(puntos, inversos)) / S,
        "r0": radio(0),
        "rf": radio(VUELTA),
    }


def _resolver_logo() -> Path:
    """Localiza logo-v2.png en /home/rixuko o dentro del repositorio.

    No recibe parámetros. Revisa la variable de entorno REOX_LOGO_V2, la ruta
    verificada en máquina y la carpeta assets/. Devuelve la primera ruta válida
    o lanza FileNotFoundError si no existe en ninguna ubicación candidata.
    """
    candidatas: list[Path] = []
    if ruta_env := os.environ.get("REOX_LOGO_V2"):
        candidatas.append(Path(ruta_env))
    candidatas.extend([
        Path("/home/rixuko/logo-v2.png"),
        RAIZ / "assets" / "logo-v2.png",
        RAIZ / "logo-v2.png",
    ])
    for ruta in candidatas:
        if ruta.is_file():
            return ruta
    raise FileNotFoundError(f"No se encontró logo-v2.png en {candidatas}")


def _resolver_montserrat() -> Path:
    """Localiza el archivo Montserrat-Variable.ttf en el sistema.

    No recibe parámetros. Revisa MONTSERRAT_FONT y el directorio ~/.fonts.
    Devuelve la primera ruta existente o lanza FileNotFoundError si falta.
    """
    candidatas: list[Path] = []
    if ruta_env := os.environ.get("MONTSERRAT_FONT"):
        candidatas.append(Path(ruta_env))
    candidatas.extend([
        Path.home() / ".fonts" / "Montserrat-Variable.ttf",
        Path("/home/rixuko/.fonts/Montserrat-Variable.ttf"),
    ])
    for ruta in candidatas:
        if ruta.is_file():
            return ruta
    raise FileNotFoundError(f"No se encontró Montserrat-Variable.ttf en {candidatas}")


@lru_cache(maxsize=1)
def _glifo_montserrat() -> frozenset[int]:
    """Obtiene el conjunto de códigos Unicode disponibles en Montserrat.

    No recibe parámetros. Lee la tabla cmap de Montserrat-Variable.ttf una sola
    vez y devuelve un frozenset de enteros Unicode para decidir el respaldo.
    """
    with TTFont(str(_resolver_montserrat())) as tt:
        return frozenset(tt.getBestCmap().keys())


@lru_cache
def fuente(tamano: int, weight: int = 500, mono: bool = False,
           fallback: bool = False) -> ImageFont.FreeTypeFont:
    """Carga la fuente Montserrat, DejaVu Sans de respaldo o DejaVu Sans Mono.

    Parámetros:
    - tamano: tamaño tipográfico en píxeles.
    - weight: peso del eje variable de Montserrat (400..800) o umbral >= 650
      para seleccionar la variante Bold de DejaVu.
    - mono: si es True carga DejaVu Sans Mono para fragmentos de código.
    - fallback: si es True carga DejaVu Sans para glifos ausentes en Montserrat.
    Devuelve una instancia ImageFont.FreeTypeFont cacheada.
    """
    if mono:
        ruta = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
            if weight >= 650
            else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        )
        return ImageFont.truetype(ruta, tamano)
    if fallback:
        ruta = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if weight >= 650
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        )
        return ImageFont.truetype(ruta, tamano)
    cara = ImageFont.truetype(str(_resolver_montserrat()), tamano)
    cara.set_variation_by_axes([weight])
    return cara


def _segmentar_texto(texto: str) -> list[tuple[str, bool]]:
    """Divide texto en tramos homogéneos según disponibilidad en Montserrat.

    Parámetros:
    - texto: cadena Unicode a segmentar.
    Devuelve una lista de tuplas (subcadena, usar_dejavu), donde usar_dejavu es
    True únicamente para caracteres que Montserrat no incluye (como θ o ⁻).
    """
    disponibles = _glifo_montserrat()
    tramos: list[tuple[str, bool]] = []
    actual: list[str] = []
    actual_fb: bool | None = None
    for caracter in texto:
        es_fb = ord(caracter) not in disponibles
        if actual_fb is None or es_fb == actual_fb:
            actual.append(caracter)
            actual_fb = es_fb
        else:
            tramos.append(("".join(actual), actual_fb))
            actual = [caracter]
            actual_fb = es_fb
    if actual and actual_fb is not None:
        tramos.append(("".join(actual), actual_fb))
    return tramos


def _ancho_mixto(texto: str, tamano: int, weight: int = 500, mono: bool = False) -> float:
    """Calcula el ancho total en píxeles de texto con respaldo por glifo.

    Parámetros:
    - texto: cadena Unicode a medir.
    - tamano: tamaño en píxeles.
    - weight: peso tipográfico.
    - mono: si es True mide en DejaVu Sans Mono.
    Devuelve la suma de anchos tipográficos en píxeles como float.
    """
    if mono:
        return fuente(tamano, weight=weight, mono=True).getlength(texto)
    return sum(
        fuente(tamano, weight=weight, fallback=usar_fb).getlength(tramo)
        for tramo, usar_fb in _segmentar_texto(texto)
    )


def etiqueta(lienzo: ImageDraw.ImageDraw, xy: tuple[float, float], texto: str,
             tamano: int, color: str | tuple[int, ...] = WHITE, weight: int = 500,
             anchor: str = "lt", mono: bool = False) -> None:
    """Pinta texto con Montserrat y respaldo DejaVu Sans solo si falta un glifo.

    Parámetros:
    - lienzo: contexto ImageDraw sobre el que se dibuja el texto.
    - xy: coordenadas (x, y) según el anclaje Pillow indicado.
    - texto: cadena Unicode a renderizar.
    - tamano: tamaño de fuente en píxeles.
    - color: color hexadecimal o tupla RGB/RGBA.
    - weight: peso tipográfico (500 medio, 600 seminegrita, 700 negrita).
    - anchor: anclaje PIL ('lt', 'lm', 'mm', 'rt', 'ls', etc.).
    - mono: si es True usa DejaVu Sans Mono para fragmentos de código.
    No devuelve ningún valor. Cuando todos los glifos existen en Montserrat se
    realiza una única llamada directa a draw.text para conservar el anclaje exacto.
    """
    if mono:
        lienzo.text(xy, texto, font=fuente(tamano, weight=weight, mono=True),
                    fill=color, anchor=anchor)
        return
    tramos = _segmentar_texto(texto)
    if len(tramos) == 1 and not tramos[0][1]:
        lienzo.text(xy, texto, font=fuente(tamano, weight=weight),
                    fill=color, anchor=anchor)
        return

    # Si hay glifos mixtos, alinea horizontalmente por ancla y verticalmente por línea base.
    x, y = xy
    ancho_total = sum(
        fuente(tamano, weight=weight, fallback=fb).getlength(sub)
        for sub, fb in tramos
    )
    if anchor[0] == "m":
        x -= ancho_total / 2
    elif anchor[0] == "r":
        x -= ancho_total

    f_base = fuente(tamano, weight=weight)
    ascent, descent = f_base.getmetrics()
    v_anchor = anchor[1] if len(anchor) > 1 else "t"
    if v_anchor == "s":
        y_base = y
    elif v_anchor == "m":
        y_base = y + (ascent - descent) / 2
    elif v_anchor == "b":
        y_base = y - descent
    else:
        y_base = y + ascent

    cursor_x = x
    for sub, fb in tramos:
        f_tramo = fuente(tamano, weight=weight, fallback=fb)
        lienzo.text((cursor_x, y_base), sub, font=f_tramo, fill=color, anchor="ls")
        cursor_x += f_tramo.getlength(sub)


def _dibujar_formula(lienzo: ImageDraw.ImageDraw, cy: int, tamano: int = 34) -> None:
    """Dibuja centrada la fórmula polar de Temple Fay con superíndice cos θ.

    Parámetros:
    - lienzo: contexto ImageDraw destino.
    - cy: coordenada vertical aproximada de la línea base centrada.
    - tamano: tamaño base en píxeles de la ecuación principal.
    No devuelve ningún valor. Separa la parte exponencial cos θ para elevarla
    sin perder legibilidad de la fuente Montserrat y su respaldo para θ.
    """
    partes = (
        ("r = e", tamano, 0),
        ("cos θ", round(tamano * 0.64), -round(tamano * 0.44)),
        (" − 2·cos(4θ) − sen⁵(θ/12)", tamano, 0),
    )
    anchos = [_ancho_mixto(txt, sz, weight=600) for txt, sz, _ in partes]
    cursor_x = (ANCHO - sum(anchos)) / 2
    y_base = cy + round(tamano * 0.32)
    for (txt, sz, dy), ancho in zip(partes, anchos):
        etiqueta(lienzo, (cursor_x, y_base + dy), txt, sz, WHITE, weight=600, anchor="ls")
        cursor_x += ancho


def _dibujar_medida_cientifica(lienzo: ImageDraw.ImageDraw, cx: int, cy: int,
                               mantisa: str, exponente: str, sufijo: str,
                               tamano: int, color: str | tuple[int, ...] = GOLD) -> None:
    """Dibuja centrada una cantidad en notación científica con superíndice limpio.

    Parámetros:
    - lienzo: contexto ImageDraw destino.
    - cx: centro horizontal en píxeles.
    - cy: centro vertical aproximado en píxeles.
    - mantisa: parte principal antes del exponente (p. ej. '1,06 × 10').
    - exponente: exponente elevado (p. ej. '−15').
    - sufijo: unidad final (p. ej. ' S').
    - tamano: tamaño principal en píxeles.
    - color: color del texto.
    No devuelve ningún valor. Evita desalineaciones tipográficas entre '⁻' y '¹⁵'.
    """
    sz_exp = round(tamano * 0.56)
    partes = (
        (mantisa, tamano, 0),
        (exponente, sz_exp, -round(tamano * 0.44)),
        (sufijo, tamano, 0),
    )
    anchos = [_ancho_mixto(txt, sz, weight=700) for txt, sz, _ in partes]
    cursor_x = cx - sum(anchos) / 2
    y_base = cy + round(tamano * 0.34)
    for (txt, sz, dy), ancho in zip(partes, anchos):
        etiqueta(lienzo, (cursor_x, y_base + dy), txt, sz, color, weight=700, anchor="ls")
        cursor_x += ancho


@lru_cache
def logo_v2(size: int = 56) -> Image.Image:
    """Carga logo-v2.png, refuerza el circuito dorado y quita el fondo oscuro.

    Parámetros:
    - size: lado en píxeles del emblema cuadrado resultante.
    Devuelve una imagen RGBA lista para pegarse con transparencia en cabecera.
    """
    cruda = Image.open(_resolver_logo()).convert("RGB").crop((270, 260, 1340, 1340))
    if size <= 80:
        # Engrosa ligeramente las pistas doradas antes de reducir para que no se pierdan.
        cruda = cruda.filter(ImageFilter.MaxFilter(5))
    reducida = cruda.resize((size, size), Image.Resampling.LANCZOS)
    arr = np.array(reducida)
    alfa = np.clip((arr[:, :, 1].astype(np.float32) - 27.0) / 38.0, 0.0, 1.0)
    brillo = np.array(ImageEnhance.Brightness(reducida).enhance(1.22))
    rgba = np.dstack((brillo, (alfa * 255).astype(np.uint8)))
    return Image.fromarray(rgba, mode="RGBA")


@lru_cache
def base() -> Image.Image:
    """Construye el fondo base (0–42 s) con estrellas, logo v2 y pastilla superior.

    No recibe parámetros. Coloca el gráfico logo v2 junto a REOX LAB en la
    cabecera (y=48..116) y la pastilla «Simulado con Python» debajo (y=132..184),
    dejando limpia la zona segura inferior (y >= 1660). Devuelve una imagen RGBA.
    """
    imagen = Image.new("RGBA", (ANCHO, ALTO), BG_RGB + (255,))
    lienzo = ImageDraw.Draw(imagen, "RGBA")
    lienzo.rectangle((0, 0, ANCHO, 9), fill=WINE_RGB + (255,))

    # Estrellas sutiles solo en el área activa para mantener limpia la zona segura.
    azar = random.Random(42)
    for _ in range(180):
        x = azar.randrange(40, ANCHO - 40)
        y = azar.randrange(360, 1615)
        luz = azar.randrange(44, 115)
        d = azar.choice((0, 1, 1, 2))
        lienzo.ellipse((x, y, x + d, y + d), fill=(luz, luz, luz + 14, 255))

    # Cabecera fija con insignia gráfica logo v2 y marca REOX LAB.
    lienzo.rounded_rectangle(
        (56, 48, 124, 116), radius=16,
        fill=(36, 8, 18, 255), outline=GOLD_RGB + (255,), width=2,
    )
    emblema = logo_v2(56)
    imagen.paste(emblema, (62, 54), emblema)
    etiqueta(lienzo, (142, 82), "REOX LAB", 35, GOLD, weight=700, anchor="lm")
    etiqueta(lienzo, (348, 83), "/  MARIPOSA DE NEÓN", 21, MUTED, weight=500, anchor="lm")

    # Pastilla «Simulado con Python» bajo la cabecera (y=132..184), nunca en el pie.
    lienzo.rounded_rectangle(
        (56, 132, 376, 184), radius=26,
        fill=(42, 14, 24, 245), outline=GOLD_RGB + (255,), width=2,
    )
    etiqueta(lienzo, (216, 158), "Simulado con Python", 22, WHITE, weight=600, anchor="mm")
    return imagen


def background() -> Image.Image:
    """Alias en RGB de la plantilla base (0–42 s) con cabecera y pastilla.

    No recibe parámetros. Devuelve la imagen base convertida a modo RGB.
    """
    return base().convert("RGB")


@lru_cache
def _overlay_codigo() -> Image.Image:
    """Precalcula la tarjeta RGBA del núcleo técnico (20–24 s) con 5 líneas reales.

    No recibe parámetros. Toma las líneas de CODE_LINES extraídas de
    butterfly.py sin recortarlas ni truncar la expresión polar. Devuelve RGBA.
    """
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    lienzo = ImageDraw.Draw(capa, "RGBA")

    izq, arr, der, aba = 36, 610, 1044, 1210
    lienzo.rounded_rectangle(
        (izq, arr, der, aba), radius=28,
        fill=(18, 17, 22, 242), outline=GOLD_RGB + (255,), width=3,
    )
    lienzo.rounded_rectangle(
        (izq, arr, der, arr + 68), radius=28, fill=(56, 20, 31, 255),
    )
    lienzo.rectangle((izq, arr + 40, der, arr + 68), fill=(56, 20, 31, 255))
    etiqueta(lienzo, (68, arr + 34), "butterfly.py  ·  radio() y punto()",
             24, GOLD_RGB + (255,), weight=700, anchor="lm", mono=True)

    y = arr + 122
    for indice, (num_linea, texto) in enumerate(CODE_LINES):
        if indice == 2:
            # Separador entre radio() y punto() para facilitar la lectura.
            lienzo.line((68, y - 22, der - 32, y - 22),
                        fill=(120, 96, 104, 180), width=2)
            y += 18
        etiqueta(lienzo, (68, y), f"{num_linea:02}", 21, GOLD_RGB + (220,),
                 weight=700, anchor="lm", mono=True)
        color = PINK if texto.lstrip().startswith("return ") else WHITE
        etiqueta(lienzo, (112, y), texto, 21, color, weight=700, anchor="lm", mono=True)
        y += 72

    lienzo.line((68, aba - 72, der - 32, aba - 72),
                fill=(120, 96, 104, 180), width=2)
    etiqueta(lienzo, (540, aba - 36),
             "Código completo en el repositorio", 25, WHITE, weight=600, anchor="mm")
    return capa


@lru_cache
def subscription() -> Image.Image:
    """Devuelve la tarjeta final (42–45 s) en vino #80001E a pantalla completa.

    No recibe parámetros. Dibuja por código la onda v6 dorada con PIL mediante
    sobremuestreo 4x (sin pegar PNG) junto a «¡Suscríbete!» en dorado, el lema
    «Ciencia y tecnología sin humo» en blanco y «@reoxlab» en dorado. Devuelve RGB.
    """
    imagen = Image.new("RGB", (ANCHO, ALTO), WINE)
    lienzo = ImageDraw.Draw(imagen)

    escala = 4
    capa_onda = Image.new("RGBA", (ANCHO * escala, 320 * escala), (0, 0, 0, 0))
    trazo_onda = ImageDraw.Draw(capa_onda)
    puntos = [
        (x * escala, (160 + 72 * math.sin((x - 180) * math.tau / 240)) * escala)
        for x in range(180, 901)
    ]
    trazo_onda.line(puntos, fill=GOLD_RGB + (255,), width=10 * escala, joint="curve")
    for px, py in (puntos[0], puntos[-1]):
        r = 5 * escala
        trazo_onda.ellipse((px - r, py - r, px + r, py + r), fill=GOLD_RGB + (255,))
    onda_suave = capa_onda.resize((ANCHO, 320), Image.Resampling.LANCZOS)
    imagen.paste(onda_suave, (0, 380), onda_suave)

    etiqueta(lienzo, (540, 775), "¡Suscríbete!", 76, GOLD, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 965), "Ciencia y tecnología", 64, WHITE, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 1055), "sin humo", 68, WHITE, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 1265), "@reoxlab", 60, GOLD, weight=700, anchor="mm")
    return imagen


def _dibujar_eje_y(lienzo: ImageDraw.ImageDraw, y_min: int, y_max: int,
                   etiqueta_eje: str = "y", color: str = "#5e5662") -> None:
    """Dibuja el eje y punteado vertical centrado en x=540.

    Parámetros:
    - lienzo: contexto ImageDraw donde se trazan los guiones.
    - y_min: coordenada superior en píxeles.
    - y_max: coordenada inferior en píxeles.
    - etiqueta_eje: texto corto junto al extremo superior del eje.
    - color: color de los guiones y de la etiqueta.
    No devuelve ningún valor.
    """
    for y in range(y_min, y_max, 18):
        lienzo.line((540, y, 540, min(y_max, y + 8)), fill=color, width=2)
    etiqueta(lienzo, (556, y_min + 6), etiqueta_eje, 26, color, weight=600, anchor="lm")


def _dibujar_progreso(lienzo: ImageDraw.ImageDraw, paso: int, subtitulo: str) -> None:
    """Dibuja el contador en vivo i/1400, su barra dorada y un pie explicativo.

    Parámetros:
    - lienzo: contexto ImageDraw sobre el que se dibuja.
    - paso: índice entero actual entre 0 y N.
    - subtitulo: leyenda breve debajo de la barra (sobre la zona segura).
    No devuelve ningún valor.
    """
    etiqueta(lienzo, (540, 1425), f"{paso}/{N}", 66, GOLD, weight=700, anchor="mm")
    lienzo.rounded_rectangle((170, 1495, 910, 1506), radius=5, fill="#383042")
    if paso > 0:
        lienzo.rounded_rectangle((170, 1495, 170 + 740 * paso / N, 1506), radius=5, fill=GOLD)
    etiqueta(lienzo, (540, 1558), subtitulo, 26, MUTED, weight=500, anchor="mm")


def _dibujar_tarjeta_inferior(lienzo: ImageDraw.ImageDraw, titulo: str | None,
                              subtitulo: str, relleno: tuple[int, int, int] = (28, 22, 26)) -> None:
    """Dibuja una tarjeta horizontal sobre la zona segura para datos de escena.

    Parámetros:
    - lienzo: contexto ImageDraw destino.
    - titulo: texto principal dorado (o None si se pinta aparte en notación científica).
    - subtitulo: línea explicativa inferior en blanco.
    - relleno: tupla RGB de fondo de la tarjeta.
    No devuelve ningún valor.
    """
    lienzo.rounded_rectangle((60, 1385, 1020, 1575), radius=28,
                             fill=relleno, outline=GOLD, width=2)
    if titulo is not None:
        etiqueta(lienzo, (540, 1450), titulo, 48, GOLD, weight=700, anchor="mm")
    etiqueta(lienzo, (540, 1525), subtitulo, 27, WHITE, weight=500, anchor="mm")


def _paso_para_fotograma(f: int) -> int:
    """Devuelve el índice de paso i (0..1400) correspondiente al fotograma f.

    Parámetros:
    - f: índice del fotograma en [0, TOTAL_FRAMES - 1].
    Comienza en i=16 en f=0 para mostrar movimiento desde el primer cuadro,
    alcanza i=1350 justo al cierre de 20–24 s (mariposa casi completa) y
    completa los últimos 50 pasos (1350..1400) entre t=24 s y t=27 s.
    """
    if f < CONTRAST_START:
        return 16 + round((1350 - 16) * f / (CONTRAST_START - 1))
    cierre_fin = CONTRAST_START + 3 * FPS - 1
    if f <= cierre_fin:
        return 1350 + round(50 * (f - CONTRAST_START) / (cierre_fin - CONTRAST_START))
    return N


def _componer_brillo(fondo_rgba: Image.Image, capa_curva: Image.Image) -> Image.Image:
    """Compone el resplandor neón y la curva nítida sobre fondo_rgba.

    Parámetros:
    - fondo_rgba: imagen RGBA con la cabecera y estrellas.
    - capa_curva: capa RGBA con los trazos, radios y puntos de Tortuga.
    Devuelve una nueva imagen RGBA compuesta.
    """
    brillo = capa_curva.resize((270, 480), Image.Resampling.BILINEAR).filter(
        ImageFilter.GaussianBlur(1.4)
    ).resize(fondo_rgba.size, Image.Resampling.BILINEAR)
    return Image.alpha_composite(Image.alpha_composite(fondo_rgba, brillo), capa_curva)


def _construir_capa_hasta(pixeles: list[tuple[float, float]], centro: tuple[int, int],
                          limite: int) -> Image.Image:
    """Traza los pasos 0..limite de la curva en una capa RGBA dada su proyección.

    Parámetros:
    - pixeles: lista de N + 1 coordenadas (x, y) en píxeles.
    - centro: coordenada (cx, cy) en píxeles desde donde salen los radios.
    - limite: índice final inclusivo del trazo en [0, N].
    Devuelve la capa RGBA generada con Tortuga.
    """
    capa = Image.new("RGBA", (ANCHO, ALTO))
    tortuga = Tortuga(ImageDraw.Draw(capa), centro, pixeles[0])
    for paso in range(limite + 1):
        tortuga.avanzar(paso, pixeles[paso])
    return capa


@lru_cache(maxsize=1)
def _geometria() -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """Calcula y cachea las proyecciones de la curva para escena y veredicto.

    No recibe parámetros. Devuelve una tupla (pixeles, pixeles_v) con las N + 1
    coordenadas proyectadas en píxeles para 0–36 s y 36–42 s respectivamente.
    """
    puntos = muestras()
    datos = medidas(puntos)
    escala = 485 / (datos["x"] * S)
    pixeles = [(CENTRO[0] + x * escala, CENTRO[1] - y * escala) for x, y in puntos]
    escala_v = 415 / (datos["x"] * S)
    pixeles_v = [(CENTRO_VEREDICTO[0] + x * escala_v, CENTRO_VEREDICTO[1] - y * escala_v) for x, y in puntos]
    return pixeles, pixeles_v


def musica(ruta: Path) -> None:
    """Genera en ruta un archivo WAV estéreo CC0 de 45 s a 48 kHz.

    Parámetros:
    - ruta: ruta del archivo WAV de salida.
    Suma osciladores sinusoidales afinados en temperamento igual con envolventes
    suaves y fundidos de entrada y salida de 1 s. No devuelve ningún valor.
    """
    tasa = 48000
    mezcla = np.zeros((DURACION * tasa, 2))
    acordes = ((45, 52, 55, 60), (41, 48, 55, 57), (48, 55, 59, 64), (43, 50, 57, 62))
    for i in range(100):
        acorde = acordes[(i // 8) % len(acordes)]
        inicio = int(i * 0.45 * tasa)
        nota = acorde[(0, 2, 1, 3, 0, 1, 2, 3)[i % 8]] + 12
        t = np.arange(min(int(1.6 * tasa), len(mezcla) - inicio)) / tasa
        fase = 2 * pi * 440 * 2 ** ((nota - 69) / 12) * t
        pulso = (1 - np.exp(-50 * t)) * np.exp(-3 * t) * np.minimum(1, (1.6 - t) * 10)
        senal = (0.14 * np.sin(fase) + 0.032 * np.sin(2 * fase) + 0.012 * np.sin(3 * fase)) * pulso
        panorama = (0.75, 0.51) if i % 2 == 0 else (0.51, 0.75)
        mezcla[inicio:inicio + len(t)] += senal[:, None] * panorama
        if i % 8 == 0:
            t = np.arange(min(int(4.1 * tasa), len(mezcla) - inicio)) / tasa
            fundido = np.minimum(1, t / 0.6) * np.minimum(1, (4.1 - t) / 0.7)
            pad = sum(np.sin(2 * pi * 440 * 2 ** ((n - 69) / 12) * t) for n in acorde)
            mezcla[inicio:inicio + len(t)] += (0.026 * fundido * pad)[:, None]
    mezcla[:tasa] *= np.linspace(0, 1, tasa)[:, None]
    mezcla[-tasa:] *= np.linspace(1, 0, tasa)[:, None]
    with wave.open(str(ruta), "wb") as archivo:
        archivo.setparams((2, 2, tasa, 0, "NONE", "not compressed"))
        archivo.writeframes(np.rint(32767 * mezcla).astype("<i2").tobytes())


def _renderizar_cuadro(f: int, curva_compuesta: Image.Image,
                       pixeles: list[tuple[float, float]],
                       pixeles_v: list[tuple[float, float]]) -> Image.Image:
    """Dibuja los elementos editoriales del fotograma f sobre curva_compuesta.

    Parámetros:
    - f: índice del fotograma en [0, CARD_START - 1].
    - curva_compuesta: imagen RGBA base con el brillo y trazo de la curva.
    - pixeles: proyección de la curva para 0–36 s.
    - pixeles_v: proyección compacta de la curva para 36–42 s.
    Devuelve la imagen RGB final del fotograma f.
    """
    imagen = curva_compuesta.copy()
    lienzo = ImageDraw.Draw(imagen, "RGBA")
    i = _paso_para_fotograma(f)

    if f < REF_START:
        # 0–3 s: Gancho en movimiento desde t=0, cero código.
        etiqueta(lienzo, (540, 260), "¿Una mariposa con una sola fórmula?",
                 44, WHITE, weight=700, anchor="mm")
        etiqueta(lienzo, (540, 322), "Curva de Temple Fay trazándose en vivo",
                 27, GOLD, weight=600, anchor="mm")
        hx, hy = pixeles[i]
        lienzo.ellipse((hx - 9, hy - 9, hx + 9, hy + 9), fill=WHITE, outline=GOLD, width=3)
        _dibujar_progreso(lienzo, i, "Pasos arcoíris con radio al centro en vivo")

    elif f < CHANGE_START:
        # 3–10 s: Referencia (fórmula y arcoíris por pasos, una cifra por plano).
        local = f - REF_START
        lienzo.rounded_rectangle((56, 342, 1024, 424), radius=20,
                                 fill=(24, 18, 26, 235), outline=GOLD, width=2)
        _dibujar_formula(lienzo, 383, tamano=34)
        hx, hy = pixeles[i]
        lienzo.ellipse((hx - 8, hy - 8, hx + 8, hy + 8), fill=WHITE, outline=GOLD, width=2)

        if local < 105:
            etiqueta(lienzo, (60, 224), "La fórmula polar", 54, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (60, 294), "Una sola ecuación genera toda la geometría",
                     28, MUTED, weight=500, anchor="lt")
            _dibujar_tarjeta_inferior(
                lienzo, "θ de 0 a 12π",
                "Seis vueltas completas alrededor del centro",
            )
        else:
            etiqueta(lienzo, (60, 224), "Arcoíris por pasos", 54, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (60, 294), "Tono HSV continuo y radios hacia el origen",
                     28, MUTED, weight=500, anchor="lt")
            _dibujar_tarjeta_inferior(
                lienzo, "1400 pasos",
                "Un radio y un punto cada siete pasos",
            )

    elif f < CODE_START:
        # 10–20 s: Cambio (desarrollo continuo a cuadro completo 9:16).
        etiqueta(lienzo, (60, 224), "Construcción paso a paso", 54, WHITE, weight=700, anchor="lt")
        etiqueta(lienzo, (60, 294), "Alas grandes, alas pequeñas y lóbulo central",
                 29, GOLD, weight=600, anchor="lt")
        lienzo.rounded_rectangle((56, 342, 1024, 424), radius=20,
                                 fill=(24, 18, 26, 210), outline=(120, 96, 104), width=2)
        _dibujar_formula(lienzo, 383, tamano=32)
        hx, hy = pixeles[i]
        lienzo.ellipse((hx - 9, hy - 9, hx + 9, hy + 9), fill=WHITE, outline=GOLD, width=3)
        _dibujar_progreso(lienzo, i, "La curva completa llena el cuadro 9:16")

    elif f < CONTRAST_START:
        # 20–24 s: Núcleo técnico (fragmento fijo de 5 líneas reales sobre simulación viva).
        etiqueta(lienzo, (60, 224), "Núcleo en Python", 58, WHITE, weight=700, anchor="lt")
        etiqueta(lienzo, (60, 298), "Una fórmula polar y su proyección (x, y)",
                 30, GOLD, weight=600, anchor="lt")
        hx, hy = pixeles[i]
        lienzo.ellipse((hx - 8, hy - 8, hx + 8, hy + 8), fill=WHITE, outline=GOLD, width=2)
        imagen = Image.alpha_composite(imagen, _overlay_codigo())

    elif f < VERDICT_START:
        # 24–36 s: Contraste (cierre frente a primeros pasos + simetría respecto al eje y).
        local = f - CONTRAST_START
        _dibujar_eje_y(lienzo, 430, 1340, etiqueta_eje="Eje y",
                       color=GOLD if local >= 6 * FPS else "#5e5662")
        if local < 6 * FPS:
            etiqueta(lienzo, (60, 224), "Casi completa vs primeros pasos",
                     50, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (60, 294), "Los últimos trazos cierran sobre el punto inicial",
                     28, GOLD, weight=600, anchor="lt")
            # Resalta los primeros 50 pasos en blanco nítido frente al cierre.
            lienzo.line(pixeles[:51], fill=WHITE, width=4)
            sx, sy = pixeles[0]
            lienzo.ellipse((sx - 18, sy - 18, sx + 18, sy + 18), outline=GOLD, width=4)
            lienzo.rounded_rectangle((620, 444, 995, 502), radius=14,
                                     fill=(36, 12, 22, 235), outline=GOLD, width=2)
            lienzo.line((sx + 16, sy - 10, 620, 473), fill=GOLD, width=3)
            etiqueta(lienzo, (807, 473), "Inicio i=0 / Fin i=1400",
                     22, GOLD, weight=700, anchor="mm")
            if i < N:
                hx, hy = pixeles[i]
                lienzo.ellipse((hx - 9, hy - 9, hx + 9, hy + 9), fill=GOLD, outline=WHITE, width=2)
            _dibujar_tarjeta_inferior(
                lienzo, "r(0) = r(12π) = 0,718282",
                "El trazo final regresa al mismo punto de partida",
            )
        else:
            etiqueta(lienzo, (60, 224), "Simetría respecto al eje y",
                     52, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (60, 294), "x(12π − θ) = −x(θ)  ·  y(12π − θ) = y(θ)",
                     28, GOLD, weight=600, anchor="lt")
            progreso = (local - 6 * FPS) / max(1, 6 * FPS - 1)
            k = min(N // 2, round(progreso * (N // 2)))
            x1, y1 = pixeles[k]
            x2, y2 = pixeles[N - k]
            lienzo.line((x1, y1, x2, y2), fill=GOLD, width=2)
            lienzo.ellipse((x1 - 9, y1 - 9, x1 + 9, y1 + 9), fill=WHITE, outline=GOLD, width=3)
            lienzo.ellipse((x2 - 9, y2 - 9, x2 + 9, y2 + 9), fill=WHITE, outline=GOLD, width=3)
            _dibujar_tarjeta_inferior(
                lienzo, None,
                "Cada punto derecho tiene su espejo exacto a la izquierda",
            )
            _dibujar_medida_cientifica(
                lienzo, 540, 1450, "Residuo: 5,78 × 10", "−14", " S", 44, GOLD,
            )

    else:
        # 36–42 s: Veredicto (3 planos de 2 s con una cifra principal por plano).
        local = f - VERDICT_START
        if local < 2 * FPS:
            etiqueta(lienzo, (60, 224), "Una sola fórmula. Curva cerrada.",
                     50, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (60, 294), "Distancia medida entre los extremos",
                     29, MUTED, weight=500, anchor="lt")
            sx, sy = pixeles_v[0]
            lienzo.ellipse((sx - 20, sy - 20, sx + 20, sy + 20), outline=GOLD, width=4)
            lienzo.rounded_rectangle((60, 1200, 1020, 1560), radius=30,
                                     fill=(28, 20, 24, 250), outline=GOLD, width=3)
            _dibujar_medida_cientifica(lienzo, 540, 1340, "1,06 × 10", "−15", " S", 70, GOLD)
            etiqueta(lienzo, (540, 1465), "El primer punto y el último coinciden",
                     32, WHITE, weight=600, anchor="mm")

        elif local < 4 * FPS:
            etiqueta(lienzo, (60, 224), "Extremos idénticos",
                     54, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (60, 294), "Radio adimensional al inicio y al cierre",
                     29, MUTED, weight=500, anchor="lt")
            _dibujar_eje_y(lienzo, 405, 1140, etiqueta_eje="y", color="#5e5662")
            lienzo.line((CENTRO_VEREDICTO, pixeles_v[0]), fill=GOLD, width=4)
            sx, sy = pixeles_v[0]
            lienzo.ellipse((sx - 12, sy - 12, sx + 12, sy + 12), fill=GOLD, outline=WHITE, width=2)
            lienzo.rounded_rectangle((60, 1200, 1020, 1560), radius=30,
                                     fill=(28, 20, 24, 250), outline=GOLD, width=3)
            etiqueta(lienzo, (540, 1335), "0,718282", 76, GOLD, weight=700, anchor="mm")
            etiqueta(lienzo, (540, 1465), "r(0) = r(12π) = e − 2",
                     34, WHITE, weight=600, anchor="mm")

        else:
            etiqueta(lienzo, (60, 224), "Envergadura medida",
                     54, WHITE, weight=700, anchor="lt")
            etiqueta(lienzo, (60, 294), "Extensión máxima en unidades de S",
                     29, MUTED, weight=500, anchor="lt")
            xs_v, ys_v = zip(*pixeles_v)
            lienzo.rectangle(
                (min(xs_v) - 10, min(ys_v) - 10, max(xs_v) + 10, max(ys_v) + 10),
                outline=GOLD, width=3,
            )
            lienzo.rounded_rectangle((60, 1200, 1020, 1560), radius=30,
                                     fill=WINE, outline=GOLD, width=3)
            etiqueta(lienzo, (540, 1335), "|x| = 2,904 S  ·  |y| = 3,130 S",
                     48, GOLD, weight=700, anchor="mm")
            etiqueta(lienzo, (540, 1465), "1400 pasos · simetría verificada en Python",
                     30, WHITE, weight=600, anchor="mm")

    return imagen.convert("RGB")


def cuadros():
    """Genera los 1350 cuadros RGB del vídeo v1.1.1 en orden a 30 fps.

    No recibe parámetros. Rinde iterativamente cada imagen PIL.Image RGB de
    1080×1920 píxeles siguiendo las 7 secciones del esqueleto maestro (0–45 s).
    """
    fondo = base()
    final = subscription()
    pixeles, pixeles_v = _geometria()

    capa = Image.new("RGBA", fondo.size)
    tortuga = Tortuga(ImageDraw.Draw(capa), CENTRO, pixeles[0])
    previo = -1
    curva_compuesta: Image.Image | None = None
    veredicto_compuesto: Image.Image | None = None

    for f in range(TOTAL_FRAMES):
        if f >= CARD_START:
            yield final
            continue
        if f < VERDICT_START:
            i = _paso_para_fotograma(f)
            if i != previo:
                for paso in range(previo + 1, i + 1):
                    tortuga.avanzar(paso, pixeles[paso])
                curva_compuesta = _componer_brillo(fondo, capa)
                previo = i
            yield _renderizar_cuadro(f, curva_compuesta, pixeles, pixeles_v)
        else:
            if veredicto_compuesto is None:
                veredicto_compuesto = _componer_brillo(
                    fondo, _construir_capa_hasta(pixeles_v, CENTRO_VEREDICTO, N),
                )
            yield _renderizar_cuadro(f, veredicto_compuesto, pixeles, pixeles_v)


@lru_cache(maxsize=16)
def frame(index: int) -> Image.Image:
    """Devuelve la imagen RGB correspondiente al fotograma index (0..1349).

    Parámetros:
    - index: índice del fotograma en [0, TOTAL_FRAMES - 1].
    Calcula directamente el estado hasta el paso del fotograma solicitado sin
    renderizar cuadros previos, y reutiliza _renderizar_cuadro(). Devuelve RGB.
    """
    if not 0 <= index < TOTAL_FRAMES:
        raise IndexError(f"Índice de fotograma fuera de rango: {index}")
    if index >= CARD_START:
        return subscription()
    fondo = base()
    pixeles, pixeles_v = _geometria()
    if index < VERDICT_START:
        capa = _construir_capa_hasta(pixeles, CENTRO, _paso_para_fotograma(index))
        return _renderizar_cuadro(index, _componer_brillo(fondo, capa), pixeles, pixeles_v)
    capa_v = _construir_capa_hasta(pixeles_v, CENTRO_VEREDICTO, N)
    return _renderizar_cuadro(index, _componer_brillo(fondo, capa_v), pixeles, pixeles_v)


def renderizar() -> Path:
    """Codifica los 1350 cuadros y la música CC0 en MP4 H.264 + AAC y su MD5.

    No recibe parámetros. Crea un directorio temporal junto al destino, escribe
    el WAV y canaliza RGB24 a FFmpeg; reemplaza el archivo final al concluir y
    guarda el resumen MD5 junto al vídeo. Devuelve la ruta del MP4 generado.
    """
    VIDEO.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=VIDEO.parent) as temporal:
        audio = Path(temporal) / "musica.wav"
        salida = Path(temporal) / VIDEO.name
        musica(audio)
        comando = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{ANCHO}x{ALTO}",
            "-framerate", str(FPS), "-i", "pipe:0", "-i", str(audio),
            "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            str(salida),
        ]
        with subprocess.Popen(comando, stdin=subprocess.PIPE) as ffmpeg:
            for imagen in cuadros():
                ffmpeg.stdin.write(imagen.tobytes())
            ffmpeg.stdin.close()
            if ffmpeg.wait():
                raise RuntimeError("FFmpeg no terminó la codificación")
        salida.replace(VIDEO)
    with VIDEO.open("rb") as archivo:
        digest = hashlib.file_digest(archivo, "md5").hexdigest()
    VIDEO.with_suffix(".mp4.md5").write_text(f"{digest}  {VIDEO.name}\n", encoding="utf-8")
    return VIDEO


if __name__ == "__main__":
    print(renderizar())
